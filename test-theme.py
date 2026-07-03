# from imgui_bundle import hello_imgui, imgui
# for name in ['white_is_white', 'imgui_colors_light', 'light_rounded', 'gray_variations']:
    # theme = getattr(hello_imgui.ImGuiTheme_, name)
    # style = hello_imgui.theme_to_style(theme)
    # wbg = style.colors[imgui.Col_.window_bg.value]
    # fbg = style.colors[imgui.Col_.frame_bg.value]
    # txt = style.colors[imgui.Col_.text.value]
    # print(name, 'WindowBg=', tuple(round(c,2) for c in wbg), 'FrameBg=', tuple(round(c,2) for c in fbg), 'Text=', tuple(round(c,2) for c in txt))

# from imgui_bundle import hello_imgui, imgui
# imgui.create_context()
# imgui.get_io()
# for name in ['white_is_white', 'imgui_colors_light', 'light_rounded', 'gray_variations', 'gray_variations_darker', 'material_flat', 'microsoft_style']:
   # theme = getattr(hello_imgui.ImGuiTheme_, name)
   # style = hello_imgui.theme_to_style(theme)
   # wbg = style.colors[imgui.Col_.window_bg.value]
   # fbg = style.colors[imgui.Col_.frame_bg.value]
   # txt = style.colors[imgui.Col_.text.value]
   # hdr = style.colors[imgui.Col_.header.value]
   # print(name)
   # print('  WindowBg=', tuple(round(c,2) for c in wbg))
   # print('  FrameBg =', tuple(round(c,2) for c in fbg))
   # print('  Text    =', tuple(round(c,2) for c in txt))
   # print('  Header  =', tuple(round(c,2) for c in hdr))
   
from imgui_bundle import hello_imgui, imgui
imgui.create_context()
imgui.get_io()
for name in ['white_is_white', 'imgui_colors_light', 'light_rounded', 'gray_variations', 'material_flat', 'microsoft_style']:
   theme = getattr(hello_imgui.ImGuiTheme_, name)
   style = hello_imgui.theme_to_style(theme)
   wbg = style.color_(imgui.Col_.window_bg.value)
   fbg = style.color_(imgui.Col_.frame_bg.value)
   txt = style.color_(imgui.Col_.text.value)
   print(name, 'WindowBg=', tuple(round(c,2) for c in wbg), 'FrameBg=', tuple(round(c,2) for c in fbg), 'Text=', tuple(round(c,2) for c in txt))