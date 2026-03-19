"""Convenience launcher — delegates to run/run_with_ngrok.py"""
import runpy, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
runpy.run_path(os.path.join('run', 'run_with_ngrok.py'), run_name='__main__')
