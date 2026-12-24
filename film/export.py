from film import *
build()
w=int(sys.argv[1]);h=w*9//16
r=Render(w,h)
out=sys.argv[2];fps=30;duration=54
cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','pipe:0','-i','mix.wav','-i','../video/the-duet.srt','-map','0:v','-map','1:a','-map','2:s','-vf','vflip,scale=1920:1080:flags=lanczos:out_color_matrix=bt709,format=yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','libx264','-threads','8','-preset','fast','-crf','16','-c:a','aac','-b:a','256k','-c:s','mov_text','-disposition:s:0','0','-metadata:s:s:0','language=eng','-metadata:s:s:0','handler_name=English CC','-metadata','title=Rosalie | The Duet','-movflags','+faststart',out]
proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
started=time.time()
for i in range(fps*duration):
 t=i/fps
 if (19.48<t<21.3 or 26.3<t<27.94 or 31.6<t<33 or 34.37<t<36.27 or 37<t<40.76):
  b=Image.blend(*[Image.frombytes('RGB',(w,h),r.frame(t+off/fps)) for off in [-.12,.16]],.5).tobytes()
 else:b=r.frame(t)
 proc.stdin.write(b)
 if i%90==0:print(i,round(time.time()-started,2),flush=True)
proc.stdin.close();sys.exit(proc.wait())
