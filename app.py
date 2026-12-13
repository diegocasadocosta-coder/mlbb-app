# O aplicativo agora abre no navegador (interface nova). Este arquivo só redireciona.
import os, runpy
os.chdir(os.path.dirname(os.path.abspath(__file__)))
runpy.run_path("servidor.py", run_name="__main__")
