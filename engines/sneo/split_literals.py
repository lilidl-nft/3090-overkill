"""MSVC 14.50 rejects raw strings over 16 KB. Copy the source and turn each long raw string into a byte array with the same bytes."""
import pathlib,re,shutil,sys
S,D=map(pathlib.Path,sys.argv[1:3])  # Sneo source, new build folder
shutil.copytree(S/"src",D/"src",dirs_exist_ok=True); shutil.copy2(S/"master.cpp",D); 
parts=None
for f in (S/"src").glob("*.h"):
    m=re.search(r'^#define DRAFT_PARTS (.*(?:\\\n.*)*)',f.read_text(encoding="utf-8"),re.M)
    if m: parts="".join(re.findall(r'"([^"]*)"',m.group(1))); print("DRAFT_PARTS in",f.name,len(parts),parts[:60]); assert "\\" not in parts
n=0; decl=[]
def arr(text):
    global n; n+=1; b=text.encode("utf-8"); assert 0 not in b
    decl.append(f"static const char bigLiteral{n}[]={{"+",".join(str(x if x<128 else x-256) for x in b)+",0};"); return f"bigLiteral{n}"
for f in (D/"src").glob("*.h"):
    t=f.read_text(encoding="utf-8"); 
    if parts is not None: t=re.sub(r'\)" DRAFT_PARTS R"\(',lambda m:parts,t)
    def sub(m): 
        return arr(m.group(1)) if len(m.group(1).encode())>15000 else m.group(0)
    u=re.sub(r'R"\((.*?)\)"',sub,t,flags=re.S)
    if u!=f.read_text(encoding="utf-8"):
        f.write_text('#include "bigliterals.h"\n'+u,encoding="utf-8",newline="\n"); print(f.name)
(D/"src/bigliterals.h").write_text("#ifndef BIGLIT\n#define BIGLIT\n"+"\n".join(decl)+"\n#endif\n",newline="\n"); print(n,"literals")
