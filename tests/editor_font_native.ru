# Run this through a real x64 Windows build beside the reviewed Scintilla.dll.
密 取 外言 '如:密'.
窗 取 外言 '../src/win32.ru'.
编 取 外言 '../src/editor.ru'.
字体 取 外言 '../src/editor_font.ru'.
作 确认 条件 为 事实, 名 为 句:
    若 非 条件 则 卒 ('FAIL: '+名). 然
    显 'PASS: '+名.
为
算 取字号 柄, 样 为 数:
    得 (窗 其 发送 柄 2062 样 0) 其 数.
法
算 取字族 柄, 样 为 数:
    存 取 密 其 缓冲 256.
    长 取 (窗 其 发指 柄 2486 样 存) 其 数.
    若 长 < 1 或 长 > 124 则 存 其 关闭. 卒 'Unbounded font style response.'. 然
    结果 取 存 其 解UTF8.
    存 其 关闭.
    得 结果.
法
算 元初 参数 为 句 阵:
    编辑库 取 密 其 动态库 ((窗 其 目录)+'Scintilla.dll').
    实例 取 窗 其 成功 ((窗 其 GetModuleHandleW) 其 调用 [空]) 'instance'.
    父 取 窗 其 控制 空 实例 'STATIC' 'ru_notepad editor font tests' 13565952 0.
    甲 取 编 其 创建 父 实例 1.
    乙 取 编 其 创建 父 实例 2.
    原文 取 'one\n甲😀 two\nend'.
    编 其 设文本 甲 原文.
    窗 其 发送 甲 2160 0 0.
    窗 其 发文 甲 2170 0 'Z'. # SCI_REPLACESEL: normal undoable edit
    窗 其 发送 甲 2160 1 3.
    窗 其 发送 甲 2222 0 9216. # SC_FOLDLEVELHEADERFLAG + base
    窗 其 发送 甲 2222 1 1025.
    窗 其 发送 甲 2231 0 0. # collapse existing fold
    窗 其 发送 甲 2051 7 363636. # foreground
    窗 其 发送 甲 2053 7 1. # bold
    窗 其 发送 甲 2054 7 1. # italic
    窗 其 发送 甲 2005 0 0. # style first bytes without recolouring
    窗 其 发送 甲 2032 0 0.
    窗 其 发送 甲 2033 3 7.
    文 取 编 其 文本 甲.
    式 取 (窗 其 发送 甲 2010 2 0) 其 数.
    可见 取 (窗 其 发送 甲 2228 1 0) 其 数.
    折 取 (窗 其 发送 甲 2230 0 0) 其 数.
    预宽 取 (窗 其 发送 甲 2243 0 0) 其 数.
    确认 (式 == 7 且 可见 == 0 且 折 == 0) 'fixture has a real style and collapsed child'.
    编 其 更换字体 甲 'Arial' 315.
    编 其 更换字体 乙 'Arial' 315.
    编 其 行号栏 甲 8.
    确认 ((取字号 甲 32)==3150 且 (取字号 甲 7)==3150 且 (取字号 甲 33)==3150 且 (取字号 甲 200)==3150) 'default, token, margin and embedded styles inherit font size'.
    确认 ((取字族 甲 32)=='Arial' 且 (取字族 甲 200)=='Arial' 且 (取字族 乙 0)=='Arial') 'existing editor controls inherit face'.
    确认 ((窗 其 发送 甲 2481 7 0) 其 数 == 363636 且 (窗 其 发送 甲 2483 7 0) 其 数 == 1 且 (窗 其 发送 甲 2484 7 0) 其 数 == 1) 'style foreground, weight and emphasis untouched'.
    确认 ((窗 其 发送 甲 2010 2 0) 其 数 == 式 且 (窗 其 发送 甲 2228 1 0) 其 数 == 可见 且 (窗 其 发送 甲 2230 0 0) 其 数 == 折) 'token assignment and fold state preserved'.
    确认 ((编 其 文本 甲)==文 且 (编 其 已变 甲) 且 (窗 其 发送 甲 2009 0 0) 其 数 == 1 且 (窗 其 发送 甲 2008 0 0) 其 数 == 3) 'dirty mixed-script text and directed selection preserved'.
    确认 ((窗 其 发送 甲 2243 0 0) 其 数 > 预宽) 'large line-number font grows its margin'.
    窗 其 发送 甲 2176 0 0.
    确认 ((编 其 文本 甲)==原文 且 非 (编 其 已变 甲)) 'undo restores original savepoint'.
    丙 取 编 其 创建字体 父 实例 3 'Arial' 315.
    确认 ((取字号 丙 32)==3150 且 (取字族 丙 7)=='Arial') 'new editor starts with the selected font'.
    确认 ((字体 其 可用字族 'Arial')=='Arial' 且 (字体 其 可用字族 'ru-notepad-missing-face-42')=='Consolas') 'installed and deliberately missing font resolve separately'.
    窗 其 成功 ((窗 其 DestroyWindow) 其 调用 [父]) 'DestroyWindow'.
    编辑库 其 关闭.
    显 'PASS: editor font native fixture complete'.
    得 0.
法
