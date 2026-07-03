from imgui_bundle import imgui, immapp, hello_imgui


def gui():
    imgui.push_style_color(imgui.Col_.window_bg, imgui.ImVec4(1, 1, 1, 1))
    imgui.begin("Panel", None)
    imgui.text("Hello, white background")
    imgui.button("A button")
    imgui.end()
    imgui.pop_style_color()


rp = hello_imgui.RunnerParams()
rp.app_window_params.window_title = "white bg test"
rp.imgui_window_params.default_imgui_window_type = hello_imgui.DefaultImGuiWindowType.no_default_window
rp.imgui_window_params.background_color = imgui.ImVec4(1, 1, 1, 1)
rp.imgui_window_params.tweaked_theme.theme = hello_imgui.ImGuiTheme_.imgui_colors_light
rp.callbacks.show_gui = gui

immapp.run(rp)
