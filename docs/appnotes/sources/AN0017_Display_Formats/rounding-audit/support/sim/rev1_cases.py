#!/usr/bin/env python3
# Case groups for rev1_drv.py. Each g_<name> runs its cases on the builds given and prints the DSL with the reading.
import os
from rev1_drv import run, cfglines, rmcfg, show, RUN

CAP = "/Users/jacomostert/c43/_Project_Improvements/_scratch/rev1-sim/cap"
KEYS = [("F1", "press F1"), ("F2", "press F2"), ("F3", "press F3"), ("F4", "press F4"), ("F5", "press F5"), ("F6", "press F6"), ("fF6", "press @f; press F6")]


def each(builds, cid, dsl, **kw):
  for b in builds:
    show(cid, b, dsl, run(b, dsl, **kw))


# item 1: defaults
def g_defaults(builds):
  each(builds, "1", "RD d")


# item 2: menu keys, RMODES routes
def g_menus(builds):
  for tag, k in KEYS:
    each(builds, "2D_" + tag, "menu DRMODE; %s; RD k" % k)
  for tag, k in KEYS:
    each(builds, "2R_" + tag, "menu RMODE; %s; RD k" % k)
  each(builds, "2M1", "menu RMODES; press F1; press F4; RD m")
  each(builds, "2M2", "menu RMODES; press F2; press F4; RD m")
  each(builds, "2M3", 'menu MODE; press "@k 17"; press @f; press F5; press F1; press F4; RD m')
  each(builds, "2M4", 'menu MODE; press "@k 17"; press @f; press F5; press F2; press F4; RD m')


def g_menus2(builds):
  each(builds, "2M3", 'menu MODE; press "@k 17"; press @f; press F5; press F1; press F4; RD m')
  each(builds, "2M4", 'menu MODE; press "@k 17"; press @f; press F5; press F2; press F4; RD m')


# item 2: captures of menus and X lines
def g_caps(builds):
  for b in builds:
    d = os.path.join(CAP, b)
    os.makedirs(d, exist_ok=True)
    c = [("mode_p2", 'menu MODE; press "@k 17"; snapmenu %s/mode_p2'),
         ("rmodes", 'menu MODE; press "@k 17"; press @f; press F5; snapmenu %s/rmodes'),
         ("rmodes_f1", 'menu MODE; press "@k 17"; press @f; press F5; press F1; snapmenu %s/rmodes_f1'),
         ("rmodes_f2", 'menu MODE; press "@k 17"; press @f; press F5; press F2; snapmenu %s/rmodes_f2'),
         ("ti_drmkey", 'nim 5; menu DRMODE; press F4; snapx %s/ti_drmkey'),
         ("ti_drmx", 'nim 3; drm; snapx %s/ti_drmx'),
         ("ti_rmkey", 'nim 5; menu RMODE; press F4; snapx %s/ti_rmkey'),
         ("ti_rmx", 'nim 3; rm; snapx %s/ti_rmx'),
         ("ti_drmkey_full", 'nim 5; menu DRMODE; press F4; snap %s/ti_drmkey_full'),
         ("ti_drmx_full", 'nim 3; drm; snap %s/ti_drmx_full'),
         ("ti_rmkey_full", 'nim 5; menu RMODE; press F4; snap %s/ti_rmkey_full'),
         ("ti_rmx_full", 'nim 3; rm; snap %s/ti_rmx_full')]
    for name, s in c:
      dsl = s % d
      show("2C_" + name, b, dsl, run(b, dsl))


# item 3: n DRM and n RM from X; mode 4 set first so a refusal leaves 4. Read from backup.cfg after off.
INPUTS = [("0", "nim 0"), ("1", "nim 1"), ("2", "nim 2"), ("3", "nim 3"), ("5", "nim 5"), ("6", "nim 6"), ("7", "nim 7"), ("-1", "nim 1; chs"),
          ("2.5", "nim 2.5"), ("string", "reg X ABC")]


def g_fromx(builds):
  for b in builds:
    for cmd in ("drm", "rm"):
      for tag, inp in INPUTS:
        rmcfg(b)
        dsl = "nim 4; %s; %s; %s; off" % (cmd, inp, cmd)
        r = run(b, dsl)
        r += cfglines(b)
        show("3_%s_%s" % (cmd, tag), b, dsl, r)
        rmcfg(b)
    d = os.path.join(CAP, b)
    os.makedirs(d, exist_ok=True)
    for cmd in ("drm", "rm"):
      for tag, inp in (("7", "nim 7"), ("string", "reg X ABC"), ("2.5", "nim 2.5"), ("-1", "nim 1; chs")):
        dsl = "nim 4; %s; %s; %s; snap %s/err_%s_%s" % (cmd, inp, cmd, d, cmd, tag)
        show("3E_%s_%s" % (cmd, tag), b, dsl, run(b, dsl))


# item 4: RM from X with DRMODE open; FIN menu open on F
def g_menuopen(builds):
  each(builds, "4a", "menu DRMODE; nim 3; rm; RD a")
  each(builds, "4b", "menu DRMODE; nim 3; drm; RD b")
  if "F" in builds:
    each(["F"], "4F1", "menu TVM; nim 3; rm; RD in_tvm; exitall; RD after_exitall")
    each(["F"], "4F2", "nim 2; rm; menu TVM; RD tvm_open; nim 3; rm; RD in_tvm; exitall; RD after_exitall")
    each(["F"], "4F3", "nim 2; rm; menu TVM; nim 3; drm; RD in_tvm; exitall; RD after_exitall")


# item 10: arithmetic
def g_arith(builds):
  for k in range(7):
    each(builds, "10D%d" % k, 'nim %d; drm; nim 2; nim 3; ÷; puts "P|X=[reg X]"' % k)
  for k in range(7):
    each(builds, "10R%d" % k, 'nim %d; rm; nim 2; nim 3; ÷; puts "P|X=[reg X]"' % k)


# item 5: persistence of DRM 5 and RM 2
def g_persist(builds):
  for b in builds:
    d = os.path.join(CAP, b)
    os.makedirs(d, exist_ok=True)
    sav = os.path.join(d, "p5.sav")
    dsl = "nim 5; drm; nim 2; rm; RD set; savest %s" % sav
    show("5a_save", b, dsl, run(b, dsl))
    with open(sav) as f:
      lines = f.read().splitlines()
    for i, l in enumerate(lines):
      if l in ("displayRoundingMode", "roundingMode"):
        print("    FILE %s = %s" % (l, lines[i + 1]))
    dsl = "loadst %s; RD loaded" % sav
    show("5a_load", b, dsl, run(b, dsl))
    dsl = "nim 5; drm; nim 2; rm; stocfg 10; nim 0; drm; nim 0; rm; RD changed; rclcfg 10; RD recalled"
    show("5b_cfg", b, dsl, run(b, dsl))
    rmcfg(b)
    dsl = "nim 5; drm; nim 2; rm; RD set; off"
    r = run(b, dsl) + cfglines(b)
    show("5c_off", b, dsl, r)
    dsl = "RD restored"
    show("5c_restart_noreset", b, dsl, run(b, dsl, reset=False))
    rmcfg(b)
    dsl = "nim 5; drm; nim 2; rm; reset; snap %s/reset_confirm" % d
    show("5d_reset_screen", b, dsl, run(b, dsl))
    dsl = "nim 5; drm; nim 2; rm; reset; press F2; RD after_yes; snap %s/reset_after" % d
    show("5d_reset_yes", b, dsl, run(b, dsl))


def _edit_after(path, out, names, value):
  # the state file writes a name line and its value on the next line
  with open(path) as f:
    lines = f.read().split("\n")
  for i, l in enumerate(lines):
    if l in names:
      lines[i + 1] = value
  with open(out, "w") as f:
    f.write("\n".join(lines))


# item 6: out-of-range restore, RM 9 and DRM 9
def g_oor(builds):
  for b in builds:
    d = os.path.join(CAP, b)
    os.makedirs(d, exist_ok=True)
    cfg = os.path.join(RUN[b], "backup.cfg")
    # 6a backup.cfg
    rmcfg(b)
    run(b, "nim 5; drm; nim 2; rm; off")
    with open(cfg) as f:
      txt = f.read()
    txt = txt.replace("roundingMode:uint8:2", "roundingMode:uint8:9").replace("displayRoundingMode:uint8:5", "displayRoundingMode:uint8:9")
    with open(cfg, "w") as f:
      f.write(txt)
    print("    EDITED " + " ".join(l for l in txt.splitlines() if l.startswith(("roundingMode:", "displayRoundingMode:"))))
    dsl = 'RD restored; nim 2; nim 3; ÷; puts "P|2/3=[reg X]"; snap %s/oor_cfg' % d
    show("6a_backupcfg", b, dsl, run(b, dsl, reset=False))
    rmcfg(b)
    # 6b state file
    base = os.path.join(d, "oor_base.sav")
    bad = os.path.join(d, "oor_9.sav")
    run(b, "nim 5; drm; nim 2; rm; savest %s" % base)
    _edit_after(base, bad, ("roundingMode", "displayRoundingMode"), "9")
    dsl = 'loadst %s; RD loaded; nim 2; nim 3; ÷; puts "P|2/3=[reg X]"; snap %s/oor_sav' % (bad, d)
    show("6b_statefile", b, dsl, run(b, dsl))
    dsl = 'loadst %s; nim 2; nim 3; ÷; puts "P|2/3=[reg X]"' % bad
    show("6b_statefile_div_only", b, dsl, run(b, dsl))


# item 6c: locate the RM byte of a config register by two saves
def g_cfgbyte(builds):
  for b in builds:
    d = os.path.join(CAP, b)
    hexes = {}
    for rmv in (0, 2, 6):
      p = os.path.join(d, "cfg_rm%d.sav" % rmv)
      run(b, "nim %d; rm; stocfg 10; savest %s" % (rmv, p))
      with open(p) as f:
        lines = f.read().split("\n")
      for i, l in enumerate(lines):
        if l == "Conf":
          hexes[rmv] = lines[i + 1]
          print("    %s R10 Conf line %d, %d hex chars (RM %d)" % (b, i + 1, len(lines[i + 1]), rmv))
    a, c, e = hexes[0], hexes[2], hexes[6]
    diff = [i for i in range(0, len(a), 2) if a[i:i + 2] != c[i:i + 2] or a[i:i + 2] != e[i:i + 2]]
    for i in diff:
      print("    %s byte %d: RM0 %s RM2 %s RM6 %s" % (b, i // 2, a[i:i + 2], c[i:i + 2], e[i:i + 2]))


# item 6c: RCLCFG of a config register whose RM byte (36, located by g_cfgbyte) is 9; DRM byte located the same way from DRM 0, 1 and 5
def g_rclcfg9(builds):
  for b in builds:
    d = os.path.join(CAP, b)
    hexes = {}
    for v in (0, 1, 5):
      p = os.path.join(d, "cfg_drm%d.sav" % v)
      run(b, "nim %d; drm; stocfg 10; savest %s" % (v, p))
      with open(p) as f:
        lines = f.read().split("\n")
      hexes[v] = lines[lines.index("Conf") + 1]
    a, c, e = hexes[0], hexes[1], hexes[5]
    drmb = [i // 2 for i in range(0, len(a), 2) if a[i:i + 2] != c[i:i + 2] or a[i:i + 2] != e[i:i + 2]]
    for i in drmb:
      print("    %s DRM byte %d: DRM0 %s DRM1 %s DRM5 %s" % (b, i, a[2 * i:2 * i + 2], c[2 * i:2 * i + 2], e[2 * i:2 * i + 2]))
    src = os.path.join(d, "cfg_drm1.sav")
    with open(src) as f:
      lines = f.read().split("\n")
    k = lines.index("Conf") + 1
    h = lines[k]
    for name, pos, val in (("rm9", 36, "09"), ("drm9", drmb[0], "%02x" % (9 ^ 1)), ("both9", None, None)):
      hh = h
      if pos is None:
        hh = hh[:72] + "09" + hh[74:]
        hh = hh[:2 * drmb[0]] + "%02x" % (9 ^ 1) + hh[2 * drmb[0] + 2:]
      else:
        hh = hh[:2 * pos] + val + hh[2 * pos + 2:]
      out = os.path.join(d, "cfg_%s.sav" % name)
      lines2 = list(lines)
      lines2[k] = hh
      with open(out, "w") as f:
        f.write("\n".join(lines2))
      dsl = 'loadst %s; nim 4; rm; nim 3; drm; RD before; rclcfg 10; RD recalled; nim 2; nim 3; ÷; puts "P|2/3=[reg X]"; snap %s/rclcfg_%s' % (out, d, name)
      show("6c_" + name, b, dsl, run(b, dsl))


# item 6 extras: the screen after RM# with RM 9, the TI control, and other operations at RM 9
def g_oor2(builds):
  for b in builds:
    d = os.path.join(CAP, b)
    bad = os.path.join(d, "oor_9.sav")
    dsl = "loadst %s; rm#; snap %s/oor_rmq" % (bad, d)
    show("6d_rmq_screen", b, dsl, run(b, dsl, allout=True))
    dsl = "loadst %s; status; snap %s/oor_status" % (bad, d)
    show("6d_status_screen", b, dsl, run(b, dsl))
    for op in ("nim 2; nim 3; xeq +", "nim 1; nim 3; ÷", "nim 2; √", "nim 7; nim 2; ÷", "nim 1.25; nim 1; xeq ×"):
      dsl = 'loadst %s; %s; puts "P|X=[reg X]"' % (bad, op)
      show("6e_ops", b, dsl, run(b, dsl))
    dsl = "nim 3; drm; drm#; dropx; nim 2; nim 3; ÷; snap %s/ti_control" % d
    show("6f_ti_control", b, dsl, run(b, dsl))


# item 7: programs from rev1prog.p47 (rev1_genp47.py)
def g_prog(builds):
  for b in builds:
    d = os.path.join(CAP, b)
    dsl = 'readp rev1prog.p47; xeq PQ; puts "P|X=[reg X]"; RD pq'
    show("7a_PQ", b, dsl, run(b, dsl))
    dsl = 'readp rev1prog.p47; xeq PR; puts "P|X=[reg X]"; RD pr'
    show("7b_PR", b, dsl, run(b, dsl))
    dsl = 'readp rev1prog.p47; reg 01 -1; xeq PK; puts "P|X=[reg X]"; snap %s/prog_pk' % d
    show("7c_PK", b, dsl, run(b, dsl, allout=True))
    dsl = 'readp rev1prog.p47; xeq PK; RD after_pk'
    show("7c_PK_state", b, dsl, run(b, dsl))
    dsl = 'readp rev1prog.p47; xeq PJ; puts "P|X=[reg X]"; snap %s/prog_pj' % d
    show("7d_PJ", b, dsl, run(b, dsl))
    dsl = 'readp rev1prog.p47; xportp PK %s/pk.rtf' % d
    show("7e_xportp", b, dsl, run(b, dsl))


PEM_IN = 'readp rev1prog.p47; gto PP; press @f; press "@k 35"; '
PEM_OUT = 'press @f; press "@k 35"; xportp PP %s/%s.rtf; RD out'


# items 7 and 8: PEM
def g_pem(builds):
  for b in builds:
    d = os.path.join(CAP, b)
    c = [("q0", PEM_IN + PEM_OUT),
         ("q_mode1", PEM_IN + 'press @f; press "@k 14"; snapmenu %s/q_mode1m; ' + PEM_OUT),
         ("q_mode1_fF3", PEM_IN + 'press @f; press "@k 14"; press @f; press F3; ' + PEM_OUT),
         ("q_rmodes", PEM_IN + 'press @f; press "@k 14"; press "@k 17"; press @f; press F5; snapmenu %s/q_rmodesm; ' + PEM_OUT),
         ("q_rmodes_F1", PEM_IN + 'press @f; press "@k 14"; press "@k 17"; press @f; press F5; press F1; snapmenu %s/q_rmodes_F1m; snap %s/q_rmodes_F1s; ' + PEM_OUT),
         ("q_rmodes_F2", PEM_IN + 'press @f; press "@k 14"; press "@k 17"; press @f; press F5; press F2; snapmenu %s/q_rmodes_F2m; snap %s/q_rmodes_F2s; ' + PEM_OUT),
         ("q_menuRMODE", PEM_IN + 'menu RMODE; snapmenu %s/q_menuRMODEm; ' + PEM_OUT),
         ("q_menuRMODE_F4", PEM_IN + 'menu RMODE; press F4; snap %s/q_menuRMODE_F4s; ' + PEM_OUT),
         ("q_menuRMODE_F5", PEM_IN + 'menu RMODE; press F5; ' + PEM_OUT),
         ("q_menuDRMODE_F4", PEM_IN + 'menu DRMODE; press F4; ' + PEM_OUT)]
    for name, s in c:
      # the export takes the capture folder and the case name, every other %s is the capture folder
      dsl =s.replace("xportp PP %s/%s.rtf", "xportp PP " + d + "/" + name + ".rtf").replace("%s", d)
      show("8_" + name, b, dsl, run(b, dsl))
      rtf = os.path.join(d, name + ".rtf")
      if os.path.exists(rtf):
        with open(rtf, errors="replace") as f:
          txt = f.read()
        import re
        body = re.sub(r"\\[a-z]+-?\d* ?|[{}]", " ", txt)
        body = " ".join(body.split())
        print("    RTF " + body[-400:])


# item 11a: inverse normal under RM 0, 3, 4, 5, 6 (M 0, S 1)
def g_normq(builds):
  for b in builds:
    for p in ("0.975", "0.3", "0.501", "0.5001", "0.50000001", "0.4999", "0.5000000000000000000000000001"):
      res = {}
      for rmv in (0, 3, 4, 5, 6):
        dsl = 'nim %d; rm; reg M 0; reg S 1; nim %s; normlⅫⅡ; puts "P|q=[reg X]"' % (rmv, p)
        r = [l for l in run(b, dsl) if l.startswith("P|") or "rror" in l or "invalid" in l.lower()]
        res[rmv] = r[0] if r else "(none)"
      same = len(set(res.values())) == 1
      print("=== 11a [%s] p=%s  DSL: nim <rm>; rm; reg M 0; reg S 1; nim %s; normlⅫⅡ  %s" % (b, p, p, "ALL SAME" if same else "DIFFER"))
      for rmv in (0, 3, 4, 5, 6):
        print("    RM %d  %s" % (rmv, res[rmv]))


# item 11b: AMORT with the HP12C flag, periodic rate 7.75/12 %, cut to 10 digits under RM
def g_amort(builds):
  cases = (("big", "10000000000000.", "70000000000."), ("12C", "100000.", "716.41"))
  for b in builds:
    for tag, pv, pmt in cases:
      for fl in (1, 0):
        res = {}
        for rmv in (0, 3, 4, 5, 6):
          setup = ('nim %d; rm; flag HP12C %d; var NPPER 360.; var {I%%/a} 7.75; var {PPER/a} 12.; var {CPER/a} 12.; var PV %s; var PMT -%s; var FV 0.; '
                   % (rmv, fl, pv, pmt))
          if b == "S":
            rng = "nim 1; p1; nim 12; p2; "
            ops = 'bal; puts "P|BAL=[reg X]"; Σint; puts "P|INT=[reg X]"; Σprn; puts "P|PRN=[reg X]"'
          else:
            rng = "nim 1; a.p1; nim 12; a.p2; "
            ops = 'bal; puts "P|BAL=[reg X]"; a.sint; puts "P|INT=[reg X]"; a.sprn; puts "P|PRN=[reg X]"'
          dsl = setup + rng + ops
          r = [l for l in run(b, dsl) if l.startswith("P|") or "rror" in l or "invalid" in l.lower() or "not found" in l]
          res[rmv] = " ".join(r)
        same = len(set(res.values())) == 1
        print("=== 11b [%s] %s HP12C=%d  DSL: %s  %s" % (b, tag, fl, dsl.replace("nim 6; rm", "nim <rm>; rm"), "ALL SAME" if same else "DIFFER"))
        for rmv in (0, 3, 4, 5, 6):
          print("    RM %d  %s" % (rmv, res[rmv]))
