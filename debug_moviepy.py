import moviepy
print(dir(moviepy))
try:
    import moviepy.audio.fx as afx
    print("moviepy.audio.fx imported")
    print(dir(afx))
except ImportError as e:
    print(f"Error: {e}")
