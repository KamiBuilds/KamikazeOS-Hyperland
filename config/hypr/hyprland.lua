-- KamikazeOS / Hyprland 0.55+
local base = (os.getenv("XDG_CONFIG_HOME") or os.getenv("HOME") .. "/.config") .. "/kamikazeos"
local control = string.format("%q", base .. "/bin/control")
hl.monitor({output="", mode="preferred", position="auto", scale=1})
hl.config({
  general={gaps_in=5,gaps_out=11,border_size=2,layout="dwindle",resize_on_border=true,
    ["col.active_border"]="rgba(7ae0d8ff)",["col.inactive_border"]="rgba(34475dff)"},
  decoration={rounding=14,blur={enabled=true,size=5,passes=2},shadow={enabled=true}},
  animations={enabled=true},
  input={kb_layout="us",follow_mouse=1,touchpad={natural_scroll=true}}
})
hl.animation({leaf="windows",enabled=true,speed=4,bezier="default",style="popin 85%"})
hl.animation({leaf="workspaces",enabled=true,speed=5,bezier="default",style="slidefade 25%"})
hl.layer_rule({match={namespace="kamikaze-bar"},blur=true,ignore_alpha=0.15})
hl.layer_rule({match={namespace="kamikaze-control"},blur=true,ignore_alpha=0.15,animation="slide top"})
hl.on("hyprland.start", function()
  hl.exec_cmd(string.format("%q",base.."/bin/start-shell"))
end)
local function exec(key,cmd) hl.bind(key,hl.dsp.exec_cmd(cmd)) end
exec("SUPER + Return",control.." terminal")
exec("SUPER + I",control.." fetch")
exec("SUPER + D",control.." navigate")
exec("SUPER + Space",control.." launcher")
exec("SUPER + L",control.." lock")
exec("SUPER + SHIFT + S",control.." screenshot")
exec("SUPER + G",control.." game")
exec("SUPER + E","dolphin")
exec("SUPER + B","xdg-open https://www.google.com")
exec("SUPER + SHIFT + E","hyprshutdown")
hl.bind("SUPER + Q",hl.dsp.window.close())
hl.bind("SUPER + V",hl.dsp.window.float({action="toggle"}))
hl.bind("SUPER + F",hl.dsp.window.fullscreen({mode="fullscreen",action="toggle"}))
for _,d in ipairs({{"Left","l"},{"Right","r"},{"Up","u"},{"Down","d"}}) do
  hl.bind("SUPER + "..d[1],hl.dsp.focus({direction=d[2]}))
end
for i=1,5 do
  hl.bind("SUPER + "..i,hl.dsp.focus({workspace=tostring(i)}))
  hl.bind("SUPER + SHIFT + "..i,hl.dsp.window.move({workspace=tostring(i),follow=true}))
end
exec("XF86AudioRaiseVolume","wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+")
exec("XF86AudioLowerVolume","wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-")
exec("XF86AudioMute","wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle")
exec("XF86MonBrightnessUp","brightnessctl set +5%")
exec("XF86MonBrightnessDown","brightnessctl set 5%-")
exec("SUPER + W",control.." walls")
exec("SUPER + S",control.." files")
exec("SUPER + T",control.." study")
exec("Print",control.." screen")
hl.layer_rule({match={namespace="kami-carousel"},blur=true,ignore_alpha=0.15})

hl.config({ecosystem={no_update_news=true}})

hl.bind("Super_L",hl.dsp.exec_cmd(control.." dashboard"),{release=true})

hl.window_rule({match={class="^kami-lab$"},float=true,center=true})
-- Kami terminal drag: detach before the native mouse grab.
hl.bind("SUPER + mouse:272", function()
  local win = hl.get_active_window()
  if win and win.class == "kami-terminal" and not win.floating then
    hl.dispatch(hl.dsp.window.float({action="set"}))
  end
end)
-- End Kami terminal drag.
hl.bind("SUPER + mouse:272", hl.dsp.window.drag(), { mouse = true })
hl.bind("SUPER + mouse:273", hl.dsp.window.resize(), { mouse = true })
hl.on("hyprland.start", function() hl.exec_cmd(string.format("%q", base.."/bin/load-titlebars")) end)
