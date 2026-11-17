function cglyphs_settoslant()
  local currentfont = font.getfont(font.current())
  local slant = currentfont.slant / 1000 -- for FakeSlant= / ;slant= fonts
      + currentfont.parameters.slant / 65536 -- for actual italic/slanted fonts
  local dimen = string.match(token.scan_string(), [[(\[@%a]+)]]) -- remove the space at the end
  local setlength = string.format([[\setlength{%s}{%sex}]], dimen, tostring(slant))
  tex.sprint(setlength)
end