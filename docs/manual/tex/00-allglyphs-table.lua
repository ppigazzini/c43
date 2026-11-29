    local backslash = utf8.char(0x5c)
    local linelen = 0x1f
    local spcs = 0
    local num = nil
    local par = nil
    local target_fontid = font.id("rfont")
    local target_font = font.getfont(target_fontid)
    local current_fontid = font.current()
    local current_font = font.getfont(current_fontid)
    local rfontpua_fontid = font.id("rfontpua") -- Private Use Area
    local isTeXfont = not string.find(current_font.filename, [[C47__]], 1, true)

    local font_has_glyph = luaotfload.aux.font_has_glyph

    local function injecttex(latex)
      tex.sprint(latex)
    end

    local function insertcell(char)
      injecttex([[&]]..(char or [[\nog]]))
    end

    local function insertspcs()
      while spcs > 0 do
        insertcell()
        spcs = spcs - 1
      end
    end

    local function insertspc()
      spcs = spcs + 1
    end

    local function insertchar(i, latex)
      if i then
        local private_use_area = (0xe000 <= i) and (i < 0xf000) and font_has_glyph(rfontpua_fontid, i)
        local virtual_glyph = (0xe800 <= i) and (i <= 0xe801)
        if font_has_glyph(target_fontid, i) or private_use_area or virtual_glyph then
          if num then
            injecttex(num)
            num = nil
          end
          insertspcs()

          local is_active = i > 0x7f and tex.catcode[i] == 13 -- active characters in the ASCII range (0-0x7f) are reserved to TeX
                                                              -- \newunicodechar forbids their redefinition
          if font_has_glyph(current_fontid, i)
              and not(isTeXfont and is_active) then
            insertcell(latex) -- in font
          else
            local color = nil
            if is_active then 
              color = "darkgreen" -- redirected
            else
              local fallback_fontid = current_font.fallback_lookup and current_font.fallback_lookup[i]
              if fallback_fontid then
                if font.getfont(fallback_fontid).filename ~= target_font.filename then
                  color = "darkblue" -- fallback
                else
                  color = "darkred" -- to be done
                end
              end
            end
            insertcell(string.format([[\textcolor{%s}{%s}]], color, latex))
          end
          par = [[\\]]
        else
          insertspc()
        end
      else
        insertspc()
      end
    end

    local function insertnum(i)
      num = string.format([[%04X: ]], i)
    end

    local function insertpar()
      if par then
        insertspcs()
        injecttex(par)
        par = nil
      else
        spcs = 0
      end
    end

    local function insert(i)
      if (i & linelen) == 0x00 then insertnum(i) end
      if (i < 0x21) or (i == 0x7f) or (i == 0xa0) then insertchar()
      else
        local char = utf8.char(i)
        if char == backslash then insertchar(i, [[\textbackslash]])
        else
          local latex = char
          if string.find([[#$%&_{}^~]], char, 1, true) then latex = backslash..latex end
          if string.find([[^~]], char, 1, true) then latex = latex..[[{}]] end
          insertchar(i, latex)
        end
      end
      if (i & linelen) == linelen then insertpar() end
    end

    for i=0x00, 0x2fff do
      insert(i)
    end

    if current_font.fallback_lookup then
      for i=0xe000, (0xe000 + linelen) do
        insert(i)
      end

      for i=0xe800, (0xe800 + linelen) do
        insert(i)
      end
    end
