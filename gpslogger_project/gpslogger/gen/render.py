import subprocess,sys,cairosvg
pcb,out=sys.argv[1],sys.argv[2]
layers=sys.argv[3] if len(sys.argv)>3 else 'F.Cu,F.SilkS,Edge.Cuts,F.Fab,F.CrtYd'
subprocess.check_call(['kicad-cli','pcb','export','svg','--layers',layers,'--page-size-mode','2','--exclude-drawing-sheet','-o','/tmp/r.svg',pcb])
cairosvg.svg2png(url='/tmp/r.svg',write_to=out,output_width=1900,background_color='#0b3d1e')
