function cglyphs_settoslant()
  local currentfont = font.getfont(font.current())
  local slant = currentfont.slant / 1000 -- for FakeSlant= / ;slant= fonts
      + currentfont.parameters.slant / 65536 -- for actual italic/slanted fonts
  local dimen = string.match(token.scan_string(), [[(\[@%a]+)]]) -- remove the space at the end
  local setlength = string.format([[\setlength{%s}{%sex}]], dimen, tostring(slant))
  tex.sprint(setlength)
end

cglyphs_target_fontid = nil

function cglyphs_getfontid()
  cglyphs_target_fontid = font.current()
end

function cglyphs_iffont()
  local iftrue = token.scan_argument(false)
  local iffalse = token.scan_argument(false)
  if cglyphs_target_fontid == font.current() then
    tex.sprint(iftrue)
  else
    tex.sprint(iffalse)
  end
end

function cglyphs_ifTeXfont()
  local iftrue = token.scan_argument(false)
  local iffalse = token.scan_argument(false)
  local font_filename = font.getfont(font.current()).filename
  if not string.find(font_filename, [[C47__]], 1, true) then
    tex.sprint(iftrue)
  else
    tex.sprint(iffalse)
  end
end

function cglyphs_char()
  local arg = token.scan_string()
  local hex = string.match(arg, '^"(%x+)$')
  local number
  if hex then number = tonumber(hex, 16)
  else number = tonumber(arg)
  end
  tex.sprint(utf8.char(number))
end