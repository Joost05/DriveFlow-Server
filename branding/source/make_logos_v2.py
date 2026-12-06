from PIL import Image, ImageDraw, ImageFont
import sys
S=1024
FONT_B='/usr/share/fonts/opentype/inter/Inter-Bold.otf'
FONT_M='/usr/share/fonts/opentype/inter/Inter-Medium.otf'

def mark(bg, badge, badge_bg):
    im=Image.new('RGBA',(S,S),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,S-1,S-1),radius=230,fill=bg)
    # DriveFlow chart line (same shape as the app icon, scaled from the 108 grid)
    k=S/108
    pts=[(29,72),(43,55),(59,63),(79,35)]
    pts=[((x-4)*k*1.0,(y+2)*k*1.0) for x,y in pts]
    d.line(pts,fill='#F0FAF6',width=int(10*k),joint='curve')
    for (x,y),c in ((pts[0],'#35B98F'),(pts[-1],'#B9E8D5')):
        r=6.5*k; d.ellipse((x-r,y-r,x+r,y+r),fill=c)
    # badge bottom-right
    cx,cy,R=S*0.76,S*0.76,S*0.2
    d.ellipse((cx-R-18,cy-R-18,cx+R+18,cy+R+18),fill=bg)
    d.ellipse((cx-R,cy-R,cx+R,cy+R),fill=badge_bg)
    badge(d,cx,cy,R)
    return im

def server_badge(d,cx,cy,R):
    w=R*1.15; h=R*0.36; g=R*0.12
    for i in range(3):
        y=cy-1.5*h-g+i*(h+g)
        d.rounded_rectangle((cx-w/2,y,cx+w/2,y+h),radius=h*0.3,fill='#1E5AA8')
        d.ellipse((cx+w/2-h*0.75,y+h*0.33,cx+w/2-h*0.41,y+h*0.67),fill='#9FD8C4')

def link_badge(d,cx,cy,R):
    # two interlocking links = integration / connection
    lw=int(R*0.17)
    a=R*0.42; b=R*0.26
    for ox,oy in ((-R*0.2,R*0.2),(R*0.2,-R*0.2)):
        x,y=cx+ox,cy+oy
        d.rounded_rectangle((x-a,y-b,x+a,y+b),radius=b,outline='#5B3FA8',width=lw)
    # rotate effect via drawing diagonally is complex; keep horizontal links offset diagonally

def wordmark(icon, title, subtitle, dark, w=822, h=216):
    im=Image.new('RGBA',(w,h),(0,0,0,0))
    ic=icon.resize((h-24,h-24),Image.LANCZOS)
    im.alpha_composite(ic,(12,12))
    d=ImageDraw.Draw(im)
    fg='#FFFFFF' if dark else '#14231F'; sub='#B8C7C2' if dark else '#4F625C'
    size=74
    while size>40 and ImageDraw.Draw(im).textlength(title,font=ImageFont.truetype(FONT_B,size))>w-h-30: size-=2
    ft=ImageFont.truetype(FONT_B,size); fs=ImageFont.truetype(FONT_M,38)
    d.text((h+14,42),title,font=ft,fill=fg)
    d.text((h+16,134),subtitle,font=fs,fill=sub)
    return im

server=mark('#1E5AA8',server_badge,'#E8F1FF')
integ=mark('#5B3FA8',link_badge,'#F0ECFF')
for name,icon,title,sub in (('server',server,'DriveFlow Server','Home Assistant-app'),
                            ('integration',integ,'DriveFlow','Home Assistant-integratie')):
    icon.save(f'{name}_icon_1024.png')
    for sz in (128,256,512): icon.resize((sz,sz),Image.LANCZOS).save(f'{name}_icon_{sz}.png')
    for dark in (False,True):
        wm=wordmark(icon,title,sub,dark)
        p=('dark_' if dark else '')+'logo'
        wm.save(f'{name}_{p}@2x.png'); wm.resize((411,108),Image.LANCZOS).save(f'{name}_{p}.png')
# preview
pv=Image.new('RGBA',(1700,760),(245,247,246,255)); d=ImageDraw.Draw(pv)
pv.alpha_composite(server.resize((300,300)),(60,60)); pv.alpha_composite(integ.resize((300,300)),(420,60))
pv.alpha_composite(Image.open('server_logo@2x.png'),(820,70)); pv.alpha_composite(Image.open('integration_logo@2x.png'),(820,300))
dk=Image.new('RGBA',(1700,230),(28,33,38,255)); pv.alpha_composite(dk,(0,530))
pv.alpha_composite(Image.open('server_dark_logo@2x.png'),(40,537)); pv.alpha_composite(Image.open('integration_dark_logo@2x.png'),(870,537))
pv.convert('RGB').save('preview.png')
