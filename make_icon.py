from PIL import Image, ImageDraw, ImageFont
S=256
im=Image.new("RGBA",(S,S),(2,7,4,255)); d=ImageDraw.Draw(im)
d.rounded_rectangle((9,9,247,247),radius=42,outline=(35,255,95,255),width=8)
# shield
d.polygon([(128,27),(211,58),(202,151),(128,222),(54,151),(45,58)],fill=(4,24,11,255),outline=(45,255,100,255))
d.line([(128,27),(211,58),(202,151),(128,222),(54,151),(45,58),(128,27)],fill=(45,255,100,255),width=7,joint="curve")
# hood and face
d.polygon([(73,117),(88,71),(128,49),(168,71),(183,117),(163,165),(128,186),(93,165)],fill=(1,5,3,255),outline=(76,255,117,255))
d.line([(91,121),(116,111),(128,116),(140,111),(165,121)],fill=(56,255,104,255),width=7)
d.ellipse((103,115,119,126),fill=(85,255,115,255)); d.ellipse((137,115,153,126),fill=(85,255,115,255))
d.rounded_rectangle((112,158,144,188),radius=7,outline=(56,255,104,255),width=5)
d.arc((119,145,137,168),180,360,fill=(56,255,104,255),width=5)
im.save("fyro.ico",format="ICO",sizes=[(256,256),(128,128),(64,64),(32,32),(16,16)])
