#include <stdint.h>
#include "widescreen_symbols.h"
#define WS_PLAYFIELD_HEIGHT 192
#define WS_SCROLL_PERIOD 256
#define WS_PACKAGE "super-mario-bros-3.enhancement.widescreen"
#define WS_PLUGIN "smb3.widescreen"
static const char *hook_ids[]={"smb3.widescreen.ground_draw","smb3.widescreen.paragoomba_draw","smb3.widescreen.spawn","smb3.widescreen.cull","smb3.widescreen.cull2","smb3.widescreen.cull4",
    "smb3.widescreen.draw2","smb3.widescreen.draw3","smb3.widescreen.dma0","smb3.widescreen.dma1","smb3.widescreen.dma2",
    "smb3.widescreen.dma3","smb3.widescreen.dma4","smb3.widescreen.spawn_end0","smb3.widescreen.spawn_end1","smb3.widescreen.spawn_end2"};
static const uint16_t hook_addrs[]={S_GroundTroop_Draw,S_ParaGoomba_Draw,0xB836,0xD3E0,0xD3DC,0xD3D8,0xD680,0xD6C7,S_DMA0,S_DMA1,S_DMA2,S_DMA3,S_DMA4,0xB872,0xB908,0xB956};
#include "widescreen_common.h"
#define V(name) R(S_##name)
static uint8_t layout[1024];
static uint8_t stage_chr[8192];
static int chr_ready;
static int cached_tileset=-1;
static unsigned capture_attempt,capture_rejected,last_slot,last_vvis;
static uint8_t native_spawn_mask[48];
static unsigned native_respawns_blocked,native_mask_returns,native_mask_fallbacks;
static int restore_spawn_mask(void) {
    int restored=0;
    for(int i=0;i<48;i++)if(native_spawn_mask[i]) {
        W(S_Level_ObjectsSpawned+i,R(S_Level_ObjectsSpawned+i)&127);
        native_spawn_mask[i]=0;restored=1;
    }
    return restored;
}
/* The native camera stays untouched. Move its picture inside the wider
 * playfield instead of exposing columns before or after the authored map. */
static int game_view_left(int cam,int width) {
    /* The four-bit header is the last screen index, not a screen count.
     * Sixteen 432-byte map pages fit below the object tables at $7B00. */
    int pages=V(Level_Width)+1;if(pages>16)pages=16;
    int left=cam-(width-256)/2,last=pages*256-width;
    if(last<0)last=0;
    if(left<0)left=0;
    if(left>last)left=last;
    return left;
}
static int game_prepare_render(int width,int x0) {
    (void)x0;return camera_x-game_view_left(camera_x,width);
}
static int game_repair_pixel(int x,int y) {return y<WS_PLAYFIELD_HEIGHT && (x<16 || x>=240);}
static int game_native_bg(int x,int y,int *tile,int *pal) {return game_bg(camera_x+x,game_world_y(y),tile,pal);}
static void game_dma(void) {
    /* Object-specific drawing can mirror/recolor pieces after the generic
     * emitter returns (notably Piranha stems). Latch the final OAM attributes,
     * while retaining the unclipped Y and signed X from the isolated draw. */
    for(int i=0;i<64;i++)if(ws.build_oam_kind[i]==1) {
        for(int p=0;p<ws.build.count;p++)if(ws.build.tile[p].x==ws.build_oam_x[i] && ws.build.tile[p].tile==R(0x201+i*4))
            ws.build.tile[p].attr=R(0x202+i*4);
    }
}
static void game_draw_native(uint32_t *out,int width,int x0) {
    const uint8_t *oam=cyc_render_oam();
    /* Restore all native sprite types over the repaired columns, including
     * specialized hazards which do not use the captured generic emitters. */
    for(int i=63;i>=0;i--) {
        const uint8_t *o=oam+i*4;if(o[0]>=WS_PLAYFIELD_HEIGHT)continue;
        draw_tile(out,width,x0,x0+o[3],o[0]+1,o[1],o[2],0);
    }
}
static int game_camera(void) {return V(Horz_Scroll)|(V(Horz_Scroll_Hi)<<8);}
static int actor_x(int n) {return R(S_Objects_X+n)|(R(S_Objects_XHi+n)<<8);}
static int game_valid(void) {return V(Level_Tileset)>0 && V(Level_Tileset)<15 && V(Level_Tileset)!=7 && V(Player_XStart) && !V(Level_ExitToMap) && !V(Level_7Vertical);}
static int game_present_valid(void) {return game_valid();}
static int game_world_y(int y) {return unwrap(cyc_render_line_scroll_y(y),V(Level_VertScroll)+y,480);}
static void game_reset(void) {cached_tileset=-1;chr_ready=0;memset(native_spawn_mask,0,sizeof native_spawn_mask);}
static void cache_chr(void) {
    CycModRegs regs;cyc_mod_regs(&regs);if(!cyc_mod_isolate_begin())return;
    /* The status-bar IRQ replaces CHR mapping. Restore the game's saved stage
     * banks only in scratch memory, then copy their pixels for the margins. */
    int ok=cyc_mod_call(0xFFAD,&regs);
    if(ok)for(int i=0;i<8192;i++)stage_chr[i]=cyc_render_chr((uint16_t)i);
    cyc_mod_isolate_end();chr_ready=ok;if(!ok)failures++;
}
static uint8_t game_chr(uint16_t addr) {if(!chr_ready)cache_chr();return stage_chr[addr&8191];}
static void game_frame_end(void) {
    if(restore_spawn_mask())native_mask_fallbacks++;
    if(!game_valid()){chr_ready=0;ws.activation_scene=UINT32_MAX;return;}
    cache_chr();
    /* Keep the activation lifetime current even while Fit shrinks to 256. */
    if(!extended || cyc_video_width()>256)return;
    int width=cyc_video_width(),left=game_view_left(game_camera(),width);
    for(int i=0;i<48;i++) {
        if(R(S_Level_Objects+1+i*3)==255)break;
        int x=R(S_Level_Objects+2+i*3)*16;
        if(x<left-16 || x>=left+width+16)ws.activated[i]=0;
    }
}
static int cache_layout(void) {
    int ts=V(Level_Tileset);if(cached_tileset==ts)return 1;
    CycModRegs regs;cyc_mod_regs(&regs);
    if(!cyc_mod_isolate_begin())return 0;
    int ptr=R(S_TileLayout_ByTileset+ts*2)|(R(S_TileLayout_ByTileset+ts*2+1)<<8);
    W(S_PAGE_A000,R(S_TileLayoutPage_ByTileset+ts));
    int ok=cyc_mod_call(S_PRGROM_Change_A000,&regs);
    if(ok)for(int i=0;i<1024;i++)layout[i]=R(ptr+i);
    cyc_mod_isolate_end();
    if(ok)cached_tileset=ts;else failures++;
    return ok;
}
static int game_bg(int wx,int wy,int *tile,int *pal) {
    if(wx<0 || wy<0 || wx/256>V(Level_Width) || wx/256>=16 || wy>=432 || !cache_layout())return 0;
    int meta=R(0x6000+(wx/256)*432+(wy/16)*16+(wx&255)/16);
    *tile=layout[meta+((wx&8)?512:0)+((wy&8)?256:0)];*pal=meta>>6;
    return 1;
}
static void capture_piece(uint16_t routine) {
    CycModRegs regs;cyc_mod_regs(&regs);
    int slot=V(SlotIndexBackup);capture_attempt++;last_slot=slot;last_vvis=R(4);
    if(slot>=8 || !R(S_Objects_State+slot)){capture_rejected++;return;}
    int world=actor_x(slot)+(int8_t)(R(1)-R(S_Objects_SpriteX+slot));
    int start=regs.y,tiles=routine==0xD680?2:3;
    if(start+tiles*4>256)return;
    if(!cyc_mod_isolate_begin())return;
    W(7,0); /* Temp_Var8: native horizontal sprite clipping only. */
    for(int i=0;i<tiles;i++)W(0x200+start+i*4,248);
    int ok=cyc_mod_call(routine,&regs);
    if(ok)for(int i=0;i<tiles;i++) {
        int a=0x200+start+i*4,y=R(a);
        if(y<239) {
            int n=(start+i*4)/4;
            ws.build_oam_kind[n]=1;ws.build_oam_x[n]=world+i*8;
            append_sprite(world+i*8,y+1,R(a+1),R(a+2));
        }
    }
    cyc_mod_isolate_end();if(!ok)failures++;
}
static void capture_object_draw(uint16_t routine) {
    CycModRegs regs;cyc_mod_regs(&regs);int slot=regs.x;
    if(slot>=8 || !R(S_Objects_State+slot))return;
    int cam=actor_x(slot)-128;
    if(!cyc_mod_isolate_begin())return;
    W(S_Horz_Scroll,cam);W(S_Horz_Scroll_Hi,cam>>8);
    W(S_Objects_SprHVis+slot,0);
    for(int i=0;i<64;i++)W(0x200+i*4,248);
    int ok=cyc_mod_call(routine,&regs);
    if(ok)for(int i=0;i<64;i++) {
        int a=0x200+i*4,y=R(a);if(y<239) {
            append_sprite(cam+R(a+3),y+1,R(a+1),R(a+2));
        }
    }
    cyc_mod_isolate_end();if(!ok)failures++;
}
static int ordinary(int id) {
    return id<S_OBJ_CHEEPCHEEPBEGIN && id!=S_OBJ_TOADANDKING && id!=S_OBJ_BONUSCONTROLLER && id!=S_OBJ_AUTOSCROLL && id!=S_OBJ_TREASURESET;
}
static void load_visible(void) {
    int width=cyc_video_width(),view_left=game_view_left(game_camera(),width);
    int left=view_left-16,right=view_left+width+16;
    uint32_t scene=2166136261u;
    for(int i=0;i<145;i++)scene=(scene^R(S_Level_Objects+i))*16777619u;
    if(ws.activation_scene!=scene){memset(ws.activated,0,sizeof ws.activated);ws.activation_scene=scene;}
    int cols[48],count=0;
    for(int i=0;i<48;i++) {
        /* The stream begins with a header byte before its three-byte records. */
        int id=R(S_Level_Objects+1+i*3);if(id==255)break;
        int x=R(S_Level_Objects+2+i*3)*16;
        if(x<left || x>=right){ws.activated[i]=0;continue;}
        if(R(S_Level_ObjectsSpawned+i)&128)ws.activated[i]=1;
        /* Controller and event records must activate at their native position. */
        /* Retry every pending visible record, including those now inside the
         * native area after a full object pool or a camera jump. The console's
         * column-only scan cannot recover records it has already passed. */
        if(!ordinary(id) || ws.activated[i])continue;
        int duplicate=0;for(int k=0;k<count;k++)duplicate|=cols[k]==x;
        if(!duplicate)cols[count++]=x;
    }
    if(!count)return;
    CycModRegs regs;cyc_mod_regs(&regs);if(!cyc_mod_isolate_begin())return;
    uint8_t before[0x800],after[0x800],flags[48],oldflags[48];
    memcpy(before,cyc_cpu_ram(),sizeof before);for(int i=0;i<48;i++)oldflags[i]=R(S_Level_ObjectsSpawned+i);
    /* Prevent a projected scan from triggering controllers that share a column. */
    for(int i=0;i<48;i++)if(!ordinary(R(S_Level_Objects+1+i*3)))W(S_Level_ObjectsSpawned+i,128);
    int ok=1;
    for(int k=0;k<count && ok;k++) {
        int camera=cols[k]-0x110;
        W(S_Horz_Scroll,camera);W(S_Horz_Scroll_Hi,camera>>8);W(0x5B,0);
        ok=cyc_mod_call(0xB836,&regs);
    }
    memcpy(after,cyc_cpu_ram(),sizeof after);for(int i=0;i<48;i++)flags[i]=R(S_Level_ObjectsSpawned+i);
    cyc_mod_isolate_end();if(!ok){failures++;return;}
    for(int i=0;i<48;i++)if(ordinary(R(S_Level_Objects+1+i*3)) && flags[i]!=oldflags[i]){W(S_Level_ObjectsSpawned+i,flags[i]);spawns++;ws.activated[i]=1;}
    /* The native loader only initializes these object fields; no guest camera,
     * scratch, controller, timing or mapper state escapes the isolated scan. */
    const int bases[]={S_Objects_X,S_Objects_XHi,S_Objects_Y,S_Objects_YHi,S_Level_ObjectID,S_Objects_State,S_Objects_SpawnIdx};
    for(size_t k=0;k<sizeof bases/sizeof bases[0];k++)for(int i=0;i<8;i++) {
        int a=bases[k]+i;if(before[a]!=after[a])W(a,after[a]);
    }
}
static int hook(uint16_t addr) {
    if(!enabled)return 0;
    if(addr==0xB872 || addr==0xB908 || addr==0xB956){native_mask_returns+=restore_spawn_mask();return 0;}
    if(addr==S_DMA0 || addr==S_DMA1 || addr==S_DMA2 || addr==S_DMA3 || addr==S_DMA4){dma_packet();return 0;}
    if(!game_valid())return 0;
    if(addr==S_GroundTroop_Draw || addr==S_ParaGoomba_Draw){capture_object_draw(addr);return 0;}
    if(addr==0xD680 || addr==0xD6C7){capture_piece(addr);return 0;}
    if(!extended || cyc_video_width()<=256)return 0;
    if(addr==0xB836) {
        load_visible();
        /* The native scan must honor the same lifetime as the projected scan.
         * A defeated wide enemy otherwise respawns at the original 4:3 edge.
         * Mask only ordinary spent records during this call, restoring the
         * guest flags at every native return; controllers remain untouched. */
        for(int i=0;i<48;i++) {
            int id=R(S_Level_Objects+1+i*3);if(id==255)break;
            if(ordinary(id) && ws.activated[i] && !(R(S_Level_ObjectsSpawned+i)&128)) {
                native_spawn_mask[i]=1;W(S_Level_ObjectsSpawned+i,R(S_Level_ObjectsSpawned+i)|128);
                native_respawns_blocked++;
            }
        }
        return 0;
    }
    if(addr==0xD3E0 || addr==0xD3DC || addr==0xD3D8) {
        CycModRegs regs;cyc_mod_regs(&regs);int slot=regs.x;
        if(slot<8) {
            int x=actor_x(slot),width=cyc_video_width(),left=game_view_left(game_camera(),width);
            /* Preserve the native vertical lifetime; broaden horizontal only. */
            if(x>=left-32 && x<left+width+32 && R(S_Objects_YHi+slot)<2){retains++;return 1;}
        }
    }
    return 0;
}
static void game_debug(char *out,size_t cap) {
    int actors=0,wings=0;for(int i=0;i<8;i++)if(R(S_Objects_State+i)){actors++;int x=actor_x(i)-game_camera();wings+=x<0||x>=256;}
    snprintf(out,cap,"\"tileset\":%d,\"pages\":%d,\"vertical\":%d,\"scroll_y\":%d,\"player_start\":%d,\"actors\":%d,\"wing_actors\":%d,\"capture_attempt\":%u,\"capture_rejected\":%u,\"last_slot\":%u,\"last_vvis\":%u,\"native_respawns_blocked\":%u,\"native_mask_returns\":%u,\"native_mask_fallbacks\":%u",
             V(Level_Tileset),V(Level_Width),V(Level_7Vertical),V(Level_VertScroll),V(Player_XStart),actors,wings,capture_attempt,capture_rejected,last_slot,last_vvis,native_respawns_blocked,native_mask_returns,native_mask_fallbacks);
}
