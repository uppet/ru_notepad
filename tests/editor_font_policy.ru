字 取 外言 '../src/editor_font_policy.ru'.
算 确认 条件 为 事实, 名 为 句:
    若 非 条件 则 卒 名. 然
    得 空.
法
默认 取 字 其 默认.
确认 (默认['family']=='Consolas' 且 默认['size10']==110) 'old default'.
设 取 字 其 解码 (字 其 编码 '等距示例 Font' 165).
确认 (设['family']=='等距示例 Font' 且 设['size10']==165) 'Unicode family and fractional point round trip'.
小 取 字 其 解码 (字 其 编码 'A:B' 60).
确认 (小['family']=='A:B' 且 小['size10']==60) 'separator can occur in family; lower bound'.
大 取 字 其 解码 (字 其 编码 'Upper' 720).
确认 (大['size10']==720) 'upper bound'.
坏们 取 ['','v2:110:Name','v1:110','v1:11?:Name','v1:000:Name','v1:059:Name','v1:721:Name','v1:070:', 'v1:070:@Vertical','v1:100:A\nB','v1:100:abcdefghijklmnopqrstuvwxyz123456'].
位 取 0.
循 (坏们 其 量) 次
    确认 ((字 其 解码 坏们[位]) == 空) 'malformed data rejected'.
    位 取 位+1.
环
确认 ((字 其 编码 'A' 125.5)=='') 'non-integral tenths rejected'.
确认 ((字 其 行号位数 1)==6 且 (字 其 行号位数 999999)==6) 'stable common margin'.
确认 ((字 其 行号位数 1000000)==7 且 (字 其 行号位数 10000000)==8) 'digit growth'.
显 'PASS editor font policy (18 assertions)'.
