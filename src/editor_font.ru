# Win64 ChooseFontW and a single bounded, versioned HKCU preference value.
密 取 外言 '如:密'.
窗 取 外言 'win32.ru'.
本地 取 外言 'i18n.ru'.
策 取 外言 'editor_font_policy.ru'.
P 取 窗 其 PTR. I 取 窗 其 I. U 取 窗 其 U.
_R 取 密 其 系统库 'advapi32.dll'.
_HKCU 取 P 其 值 '18446744071562067969'.
_长型 取 密 其 结构 [['n',U]].
_柄型 取 密 其 结构 [['h',P]].
_高度型 取 密 其 结构 [['n',I]].
_字节型 取 密 其 结构 [['n',密 其 u8]].
_Get 取 _R 其 绑定 'RegGetValueW' (密 其 签名 I ([P,P,P,U,P,P,P]) 'win64').
_Create 取 _R 其 绑定 'RegCreateKeyExW' (密 其 签名 I ([P,P,U,P,U,U,P,P,P]) 'win64').
_Set 取 _R 其 绑定 'RegSetValueExW' (密 其 签名 I ([P,P,U,U,P,U]) 'win64').
_Close 取 _R 其 绑定 'RegCloseKey' (密 其 签名 I ([P]) 'win64').
_MulDiv 取 (窗 其 内核) 其 绑定 'MulDiv' (密 其 签名 I ([I,I,I]) 'win64').
_GetDeviceCaps 取 (窗 其 图形) 其 绑定 'GetDeviceCaps' (密 其 签名 I ([P,I]) 'win64').
_Choose 取 (窗 其 对话) 其 绑定 'ChooseFontW' (密 其 签名 I ([P]) 'win64').
_CreateFont 取 (窗 其 图形) 其 绑定 'CreateFontIndirectW' (密 其 签名 P ([P]) 'win64').
_GetFace 取 (窗 其 图形) 其 绑定 'GetTextFaceW' (密 其 签名 I ([P,I,P]) 'win64').
_DeleteObject 取 (窗 其 图形) 其 绑定 'DeleteObject' (密 其 签名 I ([P]) 'win64').
_Compare 取 (窗 其 内核) 其 绑定 'CompareStringOrdinal' (密 其 签名 I ([P,I,P,I,I]) 'win64').

算 _填脸 存, 脸存:
    字节值 取 _字节型 其 新建.
    字节值 其 写 'n' 1. # LOGFONTW.lfCharSet = DEFAULT_CHARSET
    窗 其 结果 ((窗 其 RtlMoveMemory) 其 调用 [(P 其 值 (((存 其 地址) 其 数)+23)),字节值,1]).
    字节值 其 关闭.
    窗 其 结果 ((窗 其 RtlMoveMemory) 其 调用 [(P 其 值 (((存 其 地址) 其 数)+28)),脸存,脸存 其 大小]).
    得 空.
法
# Check GDI did not silently substitute another family. Keep the stored
# request, while displaying Consolas at the requested size if necessary.
算 可用字族 字族 为 句:
    默认 取 策 其 默认.
    若 字族 == 默认['family'] 则 得 字族. 然
    存 取 密 其 缓冲 96.
    脸存 取 密 其 UTF16 字族.
    系统脸 取 密 其 缓冲 132.
    dc 取 空. 字柄 取 空. 原柄 取 空.
    果 取 默认['family'].
    试
        若 (脸存 其 大小) <= 64 则
            _填脸 存 脸存.
            dc 取 窗 其 结果 ((窗 其 GetDC) 其 调用 [空]).
            若 非 (dc 其 为空) 则
                字柄 取 窗 其 结果 (_CreateFont 其 调用 [存]).
                若 非 (字柄 其 为空) 则
                    原柄 取 窗 其 结果 ((窗 其 SelectObject) 其 调用 [dc,字柄]).
                    若 非 (原柄 其 为空) 则
                        字数 取 (窗 其 结果 (_GetFace 其 调用 [dc,64,系统脸])) 其 数.
                        若 字数 > 0 且 字数 <= 64 且 (((_Compare 其 调用 [系统脸,-1,脸存,-1,1]) 其 值) 其 数) == 2 则 果 取 字族. 然
                    然
                然
            然
        然
    救 原因
        # A probe error never prevents startup or overwrites the preference.
    终
    若 原柄 != 空 且 非 (原柄 其 为空) 则 窗 其 结果 ((窗 其 SelectObject) 其 调用 [dc,原柄]). 然
    若 字柄 != 空 且 非 (字柄 其 为空) 则 窗 其 结果 (_DeleteObject 其 调用 [字柄]). 然
    若 dc != 空 且 非 (dc 其 为空) 则 窗 其 结果 ((窗 其 ReleaseDC) 其 调用 [空,dc]). 然
    系统脸 其 关闭. 脸存 其 关闭. 存 其 关闭.
    得 果.
法
_字号 取 密 其 结构 [['size',U],['owner',P],['dc',P],['logfont',P],['points',I],['flags',U],['color',U],['data',窗 其 IP],['hook',P],['template',P],['instance',P],['style',P],['kind',窗 其 W],['min',I],['max',I]].

算 _有效宽 存, 单位 为 数:
    若 单位 < 1 则 得 假. 然
    得 ((窗 其 结果 ((窗 其 WideCharToMultiByte) 其 调用 [65001,128,存,单位,空,0,空,空])) 其 数) > 0.
法
算 载入 路 为 句:
    路存 取 密 其 UTF16 路.
    名存 取 密 其 UTF16 'EditorFontV1'.
    存 取 密 其 缓冲 84.
    长存 取 _长型 其 新建.
    长存 其 写 'n' 80.
    码 取 ((_Get 其 调用 [_HKCU,路存,名存,2,空,存,长存]) 其 值) 其 数.
    长 取 (长存 其 读 'n') 其 数.
    果 取 空.
    # The two zeroed sentinel code units bound lstrlenW on corrupt values.
    若 码 == 0 且 长 >= 2 且 长 <= 80 且 长%2 == 0 则
        单位 取 长/2-1.
        若 ((窗 其 结果 ((窗 其 lstrlenW) 其 调用 [存])) 其 数) == 单位 且 (_有效宽 存 单位) 则
            果 取 策 其 解码 (存 其 解UTF16).
        然
    然
    路存 其 关闭. 名存 其 关闭. 存 其 关闭. 长存 其 关闭.
    若 果 != 空 则
        脸存 取 密 其 UTF16 果['family'].
        脸长 取 脸存 其 大小.
        脸存 其 关闭.
        若 脸长 <= 64 则 得 果. 然
    然
    得 策 其 默认.
法
算 保存 路 为 句, 字族 为 句, 大小 为 数:
    文 取 策 其 编码 字族 大小.
    若 文 == '' 则 得 87. 然
    值存 取 密 其 UTF16 文.
    若 (值存 其 大小) > 78 则 值存 其 关闭. 得 87. 然
    路存 取 密 其 UTF16 路.
    名存 取 密 其 UTF16 'EditorFontV1'.
    柄存 取 _柄型 其 新建.
    码 取 ((_Create 其 调用 [_HKCU,路存,0,空,0,2,空,柄存,空]) 其 值) 其 数.
    若 码 == 0 则
        柄 取 柄存 其 读 'h'.
        码 取 ((_Set 其 调用 [柄,名存,0,1,值存,值存 其 大小]) 其 值) 其 数.
        _Close 其 调用 [柄].
    然
    路存 其 关闭. 名存 其 关闭. 值存 其 关闭. 柄存 其 关闭.
    得 码.
法

# LOGFONTW is 92 bytes, lfHeight begins at 0, lfFaceName at 28 and
# has 32 UTF-16 code units. Borrowed address never escapes synchronous calls.
算 选择 主窗, 字族 为 句, 大小 为 数:
    若 (_字号 其 大小) != 104 或 (_字号 其 偏移 'min') != 92 则 卒 (本地 其 文本 'font.dialog_failed'). 然
    存 取 密 其 缓冲 96.
    脸存 取 密 其 UTF16 字族.
    高存 取 _高度型 其 新建.
    配 取 _字号 其 新建.
    果 取 空.
    试
        若 (脸存 其 大小) > 64 则 卒 (本地 其 文本 'font.dialog_failed'). 然
        脸指 取 P 其 值 (((存 其 地址) 其 数)+28).
        _填脸 存 脸存.
        密度 取 96.
        dc 取 窗 其 结果 ((窗 其 GetDC) 其 调用 [主窗]).
        若 非 (dc 其 为空) 则
            密度 取 (窗 其 结果 (_GetDeviceCaps 其 调用 [dc,90])) 其 数.
            窗 其 结果 ((窗 其 ReleaseDC) 其 调用 [主窗,dc]).
        然
        若 密度 <= 0 则 密度 取 96. 然
        高存 其 写 'n' (-((窗 其 结果 (_MulDiv 其 调用 [大小,密度,720])) 其 数)).
        窗 其 结果 ((窗 其 RtlMoveMemory) 其 调用 [存,高存,4]).
        配 其 写 'size' (_字号 其 大小).
        配 其 写 'owner' 主窗.
        配 其 写 'logfont' (存 其 地址).
        配 其 写 'flags' (1+64+8192+65536+8388608).
        # SCREENFONTS | INITTOLOGFONTSTRUCT | LIMITSIZE | FORCEFONTEXIST | NOSCRIPTSEL.
        # Windows may display a face-style selector; only family and size are consumed.
        配 其 写 'min' (策 其 最小).
        配 其 写 'max' (策 其 最大).
        码 取 (窗 其 结果 (_Choose 其 调用 [配])) 其 数.
        若 码 != 0 则
            单位 取 (窗 其 结果 ((窗 其 lstrlenW) 其 调用 [脸指])) 其 数.
            若 单位 < 1 或 单位 > 31 或 非 (_有效宽 脸指 单位) 则 卒 (本地 其 文本 'font.dialog_failed'). 然
            取脸 取 密 其 缓冲 64.
            窗 其 结果 ((窗 其 RtlMoveMemory) 其 调用 [取脸,脸指,2*(单位+1)]).
            新脸 取 取脸 其 解UTF16.
            取脸 其 关闭.
            新大小 取 (配 其 读 'points') 其 数.
            若 非 (策 其 合法 新脸 新大小) 则 卒 (本地 其 文本 'font.dialog_failed'). 然
            果 取 {'family':新脸,'size10':新大小}.
        另 若 (窗 其 结果 ((窗 其 CommDlgExtendedError) 其 调用 [])) 其 数 != 0 则
            卒 (本地 其 文本 'font.dialog_failed').
        然 然
    救 原因
        存 其 关闭. 脸存 其 关闭. 高存 其 关闭. 配 其 关闭.
        卒 原因.
    终
    存 其 关闭. 脸存 其 关闭. 高存 其 关闭. 配 其 关闭.
    得 果.
法
