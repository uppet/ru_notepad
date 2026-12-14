# Editor font / 编辑器字体

打开 **设置 → 样式配置器 → 默认编辑器字体**。在 Windows 字体对话框里选已安装的字体和 6–72 pt 的字号，预览后按“确定”。所选字体与字号立即用于所有已打开和新开的标签页；重新启动后仍然保留。选择 **重置编辑器字体** 恢复 Consolas、11 pt。

这个设置只更新字体和字号。不改变语法配色、粗体/斜体、折叠、选区、撤销记录或文档保存状态。标签页临时缩放仍可独立使用。Windows 字体对话框中的字形样式不覆盖语法样式。行号栏按当前字号和数字宽度计算。

若已保存的字体不再安装，编辑器临时使用 Consolas 并保留所选字号；偏好中仍保留原字体。现有字体缺少汉字时，是否能显示取决于 Windows 的字形回退及已安装字体。第一期没有按语言覆盖或 Notepad++ 配置导入。

In the English UI: **Settings → Style configurator → Default editor font**. **Reset editor font** restores Consolas, 11 pt. The setting is per Windows user; it is independent of each tab's temporary zoom.

Verification:
- `ru run tests/editor_font_policy.ru` checks the preference format and line-number digit limits independently of Windows.
- `python tools/gui_editor_font.py --runtime <Windows runtime directory> --evidence <empty evidence directory>` drives the actual Font dialog with Cancel and OK, checks existing and new tabs, selection/undo, margin, restart and reset through isolated preferences.
- `tests/editor_font_native.ru` is a separate Win64/Scintilla fixture for the actual style, fold, and font lookup APIs. Check Chinese rendering visually on Windows with a Latin-only face and an installed Chinese fallback, including high DPI. A font-name/size readback alone is not a visual glyph check.
