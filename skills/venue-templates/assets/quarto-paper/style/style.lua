-- Maps the custom-style divs in the .qmd files to LaTeX. docx reads the same names from reference.docx.
local tex = {
  ["SI Title"]            = "\\setstretch{1}\\centering\\bfseries\\fontsize{18}{27}\\selectfont",
  ["SI Paper Title"]      = "\\setstretch{1}\\centering\\bfseries\\fontsize{20}{30}\\selectfont",
  ["SI Authors"]          = "\\setstretch{1}\\itshape\\fontsize{16}{19}\\selectfont\\vspace{12pt}",
  ["SI Affiliation"]      = "\\setstretch{1}\\itshape",
  ["SI Contents Heading"] = "\\setstretch{1}\\bfseries\\fontsize{14}{17}\\selectfont\\vspace{12pt}",
  ["SI Contents"]         = "\\fontsize{14}{21}\\selectfont",
  ["SI Caption"]          = "\\setstretch{1.5}",
  ["SI Equation"]         = "\\setstretch{1}",
  ["Compact"]             = "\\centering",
  -- ACS Word template styles (manuscript)
  ["BA_Title"]            = "\\setstretch{1.5}\\centering\\fontsize{22}{33}\\selectfont",
  ["BB_Author_Name"]      = "\\setstretch{2}\\centering",
  ["BC_Author_Address"]   = "\\setstretch{2}\\centering",
  ["BD_Abstract"]         = "\\setstretch{2}",
  ["BG_Keywords"]         = "\\setstretch{2}",
  ["BI_Email_Address"]    = "\\setstretch{2}",
  ["VA_Figure_Caption"]   = "\\setstretch{2}",
  ["VC_Scheme_Title"]     = "\\setstretch{2}",
  ["VD_Table_Title"]      = "\\setstretch{2}",
  ["TD_Acknowledgments"]  = "\\setstretch{2}",
  ["SI Subheading"]       = "\\fontsize{14}{21}\\selectfont",
}
function Div(el)
  local s = el.attributes["custom-style"]
  if FORMAT:match("latex") and s and tex[s] then
    local out = { pandoc.RawBlock("latex", "{" .. tex[s]) }
    for _, b in ipairs(el.content) do out[#out + 1] = b end
    out[#out + 1] = pandoc.RawBlock("latex", "\\par}")
    return out
  end
end
