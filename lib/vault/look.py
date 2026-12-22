"""The new dashboard's look for the owner's Vault page: its own copy of the shell's colours and tab bar, no script, no outside file."""
CSS = """
:root{color-scheme:dark;--in:#eef3f8;--text:#cad3dc;--dim:#bcc7d2;--low:#98a5b2;--cy:#19cfe0;--ink:#02181c;--p:min(100vw/1920,100vh/1080)}
*{box-sizing:border-box;margin:0;padding:0}
html{background:#030506}
body{min-height:100vh;color:var(--in);font:430 max(15px,18*var(--p))/1.45 system-ui,"Segoe UI",Roboto,sans-serif;background:radial-gradient(89vw 104vh at 2% -10%,rgb(148 202 244/.135),rgb(148 202 244/.105) 50%,rgb(148 202 244/.05) 100%,transparent 200%) fixed}
a{color:inherit;text-decoration:none}a:hover{color:var(--cy)}
:focus-visible{outline:2px solid var(--cy);outline-offset:4px;border-radius:4px}
nav{position:absolute;inset:calc(46*var(--p)) calc(96*var(--p)) auto;display:grid;grid-template-columns:repeat(5,calc(316*var(--p))) 1fr;color:var(--dim);font-size:max(15px,19*var(--p))}
nav a{justify-self:start;position:relative}
nav .on{color:var(--in);font-weight:600}
nav .on::before{content:'';position:absolute;left:0;top:calc(-16*var(--p));width:max(20px,26*var(--p));height:max(3px,4*var(--p));border-radius:2px;background:#dfe9f5}
.v{padding:calc(190*var(--p)) calc(96*var(--p)) calc(120*var(--p)) calc(620*var(--p));max-width:calc(1500*var(--p));display:grid;gap:max(22px,34*var(--p))}
.back{position:absolute;left:calc(96*var(--p));top:calc(196*var(--p));color:var(--dim)}
.k{display:none}
h1{font-size:max(27px,40*var(--p));line-height:1.1;font-weight:560;letter-spacing:-.015em;overflow-wrap:anywhere}
.sub{color:var(--text);overflow-wrap:anywhere}header .sub{margin-top:max(10px,16*var(--p))}
.sub:first-letter,.f>span:first-letter,legend:first-letter,small:first-letter,.c b:first-letter,dt:first-letter,dd:first-letter,button:first-letter,.btn:first-letter,.note:first-letter{text-transform:uppercase}
.sub a{color:var(--in);text-decoration:underline;text-decoration-color:var(--low);text-underline-offset:.2em}
form{display:grid;gap:max(22px,32*var(--p))}
.f{display:grid;gap:8px}.f>span,legend{display:block;font-weight:600}
small{display:block;color:var(--low);font-size:max(13px,16*var(--p))}
input,textarea{width:100%;min-height:48px;padding:12px 14px;font:inherit;color:var(--in);background:rgb(200 220 240/.06);border:0;border-radius:10px}
textarea{resize:vertical}::placeholder{color:#7f8c99}
input:focus-visible,textarea:focus-visible{outline-offset:0;border-radius:10px}
.val input{letter-spacing:.12em}
fieldset{border:0;display:grid;min-width:0}legend{margin-bottom:6px}
.c{display:grid;grid-template-columns:auto 1fr;column-gap:14px;align-items:center;padding:12px 0;cursor:pointer}
.c+.c{border-top:1px solid rgb(200 220 240/.07)}
.c input{width:20px;min-height:20px;grid-row:span 2;accent-color:var(--cy)}
.c b{display:block;font-weight:430;color:var(--dim)}.c small{grid-column:2}
.c:has(input:checked) b{color:var(--in);font-weight:600}
form:has(.c input[value=ruled]) .rules{display:none}
form:has(.c input[value=ruled]:checked) .rules{display:grid}
.go{display:flex;flex-wrap:wrap;gap:12px 28px;align-items:center}
button,.btn{display:inline-block;font:inherit;font-weight:600;color:var(--ink);background:var(--cy);border:0;border-radius:99px;padding:max(11px,12*var(--p)) max(22px,26*var(--p));cursor:pointer}
.btn:hover{color:var(--ink)}
.btn.ghost{color:var(--dim);background:none;font-weight:430;padding-inline:0}.btn.ghost:hover{color:var(--cy)}
.note{color:var(--cy);overflow-wrap:anywhere}
.facts{display:grid;grid-template-columns:auto auto minmax(0,1fr);gap:0 max(28px,56*var(--p))}
dt{color:var(--low);font-size:max(13px,16*var(--p))}dd{overflow-wrap:anywhere}
@media (max-width:899px){
  body{min-height:100svh}
  .v{padding:max(40px,env(safe-area-inset-top)) 24px calc(96px + env(safe-area-inset-bottom));max-width:none}
  .back{position:static;padding:4px 0}h1{font-size:29px}input,textarea{font-size:16px}
  nav{position:fixed;inset:auto 0 0;padding:0 24px calc(6px + env(safe-area-inset-bottom));display:flex;justify-content:space-between;font-size:14.5px;background:linear-gradient(transparent,#0a0e12 40%);z-index:1}
  nav a{height:50px;display:flex;align-items:center}nav .on::before{top:5px;width:20px;height:3px}
  .facts{grid-template-columns:auto 1fr;row-gap:14px}.facts div:last-child{grid-column:1/-1}
}
"""
TABS = (("Home", "/new"), ("Team", "/new/chat"), ("Sites", "/new/sites"), ("Health", "/new/health"),
        ("Finance", "/new/finance"), ("Machine", "/new/vitals"))
BAR = "<nav>" + "".join(f'<a href="{to}"{" class=on" if name == "Machine" else ""}>{name}</a>' for name, to in TABS) + "</nav>"
