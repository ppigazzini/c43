# Where the pictures in AN0020 come from

Nothing here was drawn by hand and nothing was retouched.

## `a20-NN.png` — from the note's own word-processor source

`AN0020_20260829_C47_R47_Matrix_and_Vector_02.docx`, one file up. Word shows most of these as a
crop of a full 400x240 simulator capture: a menu strip, a softkey row, one line of the display.
Each file here is that crop, taken from the embedded image with the `a:srcRect` rectangle Word
records beside it, so the picture in the note is the strip the word-processor document showed.

There are forty-five of them, numbered in the order the drawings appear in the document.

## `vdc-NN.png` — from the vector display conventions source

`res/vector_display_conventions_03.docx`. There are seventeen of them and none is cropped:
fourteen simulator captures at 800x218 and three coordinate diagrams at 474x428.

## `sketch-aircraft.png`, `sketch-thrust.png`

`res/sketch_aircraft.png` and `res/sketch_thrust.png`, copied unchanged. The word-processor
document redraws these two figures as native drawing objects rather than images, so the PNG in
`res/` is the form that reaches the note.

## Regenerating

The extractor is in `_Project_Improvements/_scratch/an0020-ltx/`. `model.py` numbers the drawings of
the document body in order, and `export2.py` writes the cropped PNGs from that same numbering, so a
picture's number in the note and its file on disk cannot drift apart. `pngcrop.py` does the crop in
pure Python, since neither PIL nor ImageMagick is on this host.

    python3 export2.py <unpacked-docx-dir> a20- screens a20-manifest.txt

The manifest records, per file, the pixel size, the width the source document gave it, the media
file it came from and the crop applied.

## The captures themselves

These are not fresh `--reset` captures driven by the keystrokes printed beside them. They are the
captures the two word-processor sources already contained. Before this note is published, each one
should be re-shot from a known build, so that the set can be regenerated and diffed. That work is
not done.
