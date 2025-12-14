from moviepy import AudioFileClip
print(dir(AudioFileClip))
try:
    from moviepy import afx
    print(dir(afx.AudioLoop))
except:
    pass
