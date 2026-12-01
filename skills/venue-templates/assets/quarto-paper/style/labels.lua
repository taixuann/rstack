-- Automatic numbering for figures, schemes, tables, equations and sections, and the references to them.
-- Nothing is typed by hand: write `![caption](img){#fig:x}`, `: caption {#tbl:x}`, `# Title {#sec:x}`
-- and refer to them as `@fig:x`, `@tbl:x`, `@sec:x`. A panel letter goes in the suffix: `@fig:x [B]` -> "Figure 1B".
-- Look and wording come from the `numbering:` block of the document's _metadata.yml. See style/README.md.
local S = pandoc.utils.stringify

local defaults = {
  prefix = "",                                     -- "S" for a Supporting Information
  name = { fig = "Figure", sch = "Scheme", tbl = "Table", eq = "eq", sec = "Section" },
  style = { fig = "Compact", figcap = "Normal", sch = "Normal", tbl = "Normal", sec = "Normal" },
}
local cfg = defaults
local kinds = { "fig", "sch", "tbl", "eq", "sec" }
local labels, order = {}, {}   -- id -> {kind=, n=, text=, title=}

local function kind_of(id)
  for _, k in ipairs(kinds) do
    if id:sub(1, #k + 1) == k .. ":" then return k end
  end
end

local function read_meta(meta)
  local m = meta.numbering
  if not m then return end
  cfg = { prefix = defaults.prefix, name = {}, style = {} }
  for k, v in pairs(defaults.name) do cfg.name[k] = v end
  for k, v in pairs(defaults.style) do cfg.style[k] = v end
  if m.prefix then cfg.prefix = S(m.prefix) end
  for k, v in pairs(m.name or {}) do cfg.name[k] = S(v) end
  for k, v in pairs(m.style or {}) do cfg.style[k] = S(v) end
end

local function register(id, kind, counters, title)
  if not id or id == "" or labels[id] then return end
  counters[kind] = (counters[kind] or 0) + 1
  local num = cfg.prefix .. counters[kind]
  labels[id] = { kind = kind, n = counters[kind], num = num, text = cfg.name[kind] .. " " .. num, title = title }
  order[#order + 1] = id
end

local function eq_id(para)
  local last = para.content[#para.content]
  if last and last.t == "Str" then return last.text:match("^{#(eq:[%w%-_:]+)}$") end
end

-- pandoc may keep the id on the table, or leave "{#tbl:x}" as the last word of the caption
local function table_id(el)
  if kind_of(el.identifier) == "tbl" then return el.identifier, false end
  local cap = el.caption.long[1]
  local last = cap and cap.content[#cap.content]
  if last and last.t == "Str" then
    local id = last.text:match("^{#(tbl:[%w%-_:]+)}$")
    if id then return id, true end
  end
end

local function collect(doc)
  local counters = {}
  doc:walk({
    Figure = function(el) local k = kind_of(el.identifier); if k == "fig" or k == "sch" then register(el.identifier, k, counters) end end,
    Table = function(el) local id = table_id(el); if id then register(id, "tbl", counters) end end,
    Header = function(el) if el.level == 1 and kind_of(el.identifier) == "sec" then register(el.identifier, "sec", counters, el.content) end end,
    Para = function(el) local id = eq_id(el); if id then register(id, "eq", counters) end end,
  })
end

-- keep a caption on the page of its figure or table (LaTeX; docx is handled in postprocess.py)
local function glue()
  return FORMAT:match("latex") and pandoc.RawBlock("latex", "\\nopagebreak[4]") or pandoc.Null()
end

local function caption_div(kind, id, caption_blocks)
  local l = labels[id]
  local inl = pandoc.Inlines({ pandoc.Strong({ pandoc.Str(l.text .. ".") }) })
  local cap = caption_blocks and caption_blocks[1] and caption_blocks[1].content
  if cap and #cap > 0 then inl:insert(pandoc.Space()); inl:extend(cap) end
  local style = (kind == "fig") and cfg.style.figcap or cfg.style[kind]
  return pandoc.Div({ pandoc.Para(inl) }, pandoc.Attr("", {}, { ["custom-style"] = style }))
end

-- Printed width of a PNG from its stored resolution (pHYs chunk, pixels per metre), so every output
-- format places a figure at the size style/compose_panels.py gave it. Returns inches, or nil.
local function png_width_in(path)
  local f = io.open(path, "rb"); if not f then return nil end
  local data = f:read(4096); f:close()
  if not data or data:sub(2, 4) ~= "PNG" then return nil end
  local w = string.unpack(">I4", data, 17)
  local at = data:find("pHYs", 1, true); if not at then return nil end
  local ppm = string.unpack(">I4", data, at + 4)
  if ppm == 0 then return nil end
  return w / (ppm * 0.0254)
end

local function figure(el)
  local k = kind_of(el.identifier)
  if k ~= "fig" and k ~= "sch" then return nil end
  local img = el.content[1] and el.content[1].content and el.content[1].content[1]
  if img and img.t == "Image" then
    img.caption = {}
    if not img.attributes.width then
      local inches = png_width_in(img.src)
      if inches then img.attributes.width = string.format("%.3fin", inches) end
    end
    -- PDF output takes the vector twin that compose_panels.py wrote next to the PNG
    local vec = img.src:gsub("%.png$", ".pdf")
    if FORMAT:match("latex") and vec ~= img.src then
      local f = io.open(vec, "rb")
      if f then f:close(); img.src = vec end
    end
  end
  local pic = pandoc.Div({ pandoc.Para(el.content[1].content) }, pandoc.Attr("", {}, { ["custom-style"] = cfg.style.fig }))
  return { pic, glue(), caption_div(k, el.identifier, el.caption.long) }
end

local function table_(el)
  local id, inline = table_id(el)
  if not id then return nil end
  if inline then
    local c = el.caption.long[1].content
    table.remove(c)
    if c[#c] and c[#c].t == "Space" then table.remove(c) end
  end
  local cap = caption_div("tbl", id, el.caption.long)
  el.caption = pandoc.Caption({})
  el.identifier = ""
  return { cap, glue(), el }
end

local function header(el)
  if el.level == 1 and kind_of(el.identifier) == "sec" then
    local inl = pandoc.Inlines({ pandoc.Str(labels[el.identifier].text .. "."), pandoc.Space() })
    inl:extend(el.content)
    el.content = inl
    return el
  end
end

local function para(el)
  local id = eq_id(el)
  if not id then return nil end
  table.remove(el.content)                                   -- the {#eq-id} marker
  if el.content[#el.content] and el.content[#el.content].t == "Space" then table.remove(el.content) end
  el.content:insert(pandoc.Str("\u{2003}\u{2003}(" .. labels[id].num .. ")"))
  return el
end

local function cite(el)
  local out = pandoc.Inlines({})
  for i, c in ipairs(el.citations) do
    local l = labels[c.id]
    if not l then return nil end                              -- a real bibliography key: leave to citeproc
    if i > 1 then out:insert(pandoc.Str(", ")) end
    out:insert(pandoc.Str(l.text))
    if #c.suffix > 0 then
      local suf = pandoc.Inlines(c.suffix)
      if suf[1].t == "Space" then table.remove(suf, 1) end
      out:extend(suf)
    end
  end
  return out
end

local function contents(el)
  if el.identifier ~= "sec:contents" then return nil end
  local inl = pandoc.Inlines({})
  for _, id in ipairs(order) do
    local l = labels[id]
    if l.kind == "sec" then
      if #inl > 0 then inl:insert(pandoc.LineBreak()) end
      inl:insert(pandoc.Strong({ pandoc.Str(l.text .. ".") }))
      inl:insert(pandoc.Space())
      inl:extend(l.title)
    end
  end
  el.content = { pandoc.Para(inl) }
  el.identifier = ""
  return el
end

function Pandoc(doc)
  read_meta(doc.meta)
  collect(doc)
  return doc:walk({ Figure = figure, Table = table_, Header = header, Para = para, Cite = cite, Div = contents })
end
