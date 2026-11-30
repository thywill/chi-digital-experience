import re, pathlib
A = pathlib.Path("assets")
# (file, x, y, w, h) in the 1217.84 x 276.32 illustration frame, from Figma mask offsets
L = [
 ("v1", 0, 95.467, 1217.836, 185.921),
 ("v2", 254.218, 94.399, 701.495, 179.865),
 ("g1", -4.989, 53.321, 1268.58, 72.1143, "c1"),
 ("g2", -0.6236, 145.407, 1218.46, 57.1875),
 ("g3", 198.989, 107.719, 24.5419, 19.5831), ("g4", 284.422, 107.588, 22.3827, 18.4191),
 ("g5", 283.896, 135.072, 7.23022, 8.24988), ("g6", 198.463, 135.072, 7.2302, 8.24988),
 ("g7", 207.203, 107.719, 24.5419, 19.5831), ("g8", 292.636, 107.588, 22.3827, 18.4191),
 ("g9", 292.11, 135.072, 7.23022, 8.24988), ("g10", 206.677, 135.072, 7.2302, 8.24988),
 ("g11", -3.927, 107.588, 347.739, 35.734),
 ("v3", 855.332, 129.323, 363.127, 8.18506),
 ("g12", 186.455, 2.333, 846.304, 180.224),
 ("g13", 941.61, 102.525, 155.442, 40.9081),
 ("v4", 539.964, 198.852, 137.908, 62.321),
 ("g14", 554.918, 166.336, 103.369, 83.5753),
 ("g15", 460.702, 173.853, 286.376, 75.8451),
]
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1217.84" height="276.32" viewBox="0 0 1217.84 276.32" fill="none">',
 '<defs><clipPath id="frame"><rect x="0.96" y="0" width="1216.1" height="276.32"/></clipPath>',
 '<clipPath id="c1"><rect x="0" y="23.107" width="1217.84" height="79.128"/></clipPath></defs>',
 '<g clip-path="url(#frame)">']
for item in L:
    f, x, y, w, h = item[:5]
    src = (A / f"{f}.svg").read_text()
    vb = re.search(r'viewBox="([^"]+)"', src).group(1)
    inner = re.sub(r'^.*?<svg[^>]*>', '', src, flags=re.S).rsplit('</svg>', 1)[0]
    inner = re.sub(r'\sid="[^"]*"', '', inner)
    el = f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="{vb}" preserveAspectRatio="none" overflow="visible">{inner}</svg>'
    if len(item) > 5: el = f'<g clip-path="url(#{item[5]})">{el}</g>'
    out.append(el)
out.append('</g></svg>')
(A / "skyline.svg").write_text("\n".join(out))
print("ok", len("\n".join(out)))
