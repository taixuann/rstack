-- Convert PDF image references to PNG inside <deck>/_raster/ during Quarto render.
-- Stops the build if pdftoppm is missing, fails, or writes no file.

local raster_dir = "_raster"

local function ensure_dir(dir)
  if pandoc.system and pandoc.system.make_directory then
    pandoc.system.make_directory(dir, true)
  end
end

local function file_nonempty(path)
  local f = io.open(path, "rb")
  if not f then
    return false
  end
  local size = f:seek("end")
  f:close()
  return size and size > 0
end

local function hash_path(s)
  if pandoc.utils and pandoc.utils.sha1 then
    return pandoc.utils.sha1(s):sub(1, 12)
  end
  return pandoc.sha1(s):sub(1, 12)
end

function Image(img)
  local src = img.src
  if not src or src:match("^https?://") or not src:lower():match("%.pdf$") then
    return nil
  end
  ensure_dir(raster_dir)
  local base = src:match("([^/\\]+)%.pdf$") or src:match("([^/\\]+)%.[Pp][Dd][Ff]$") or "figure"
  local stem = raster_dir .. "/" .. base .. "-" .. hash_path(src)
  local png = stem .. ".png"
  os.remove(png)

  local ok, err = pcall(pandoc.pipe, "pdftoppm", { "-png", "-singlefile", "-scale-to", "4000", src, stem }, "")
  if not ok or not file_nonempty(png) then
    local reason = ok and "pdftoppm produced no output" or tostring(err)
    io.stderr:write("FAIL pdf-to-png: cannot convert " .. src .. " with pdftoppm: " .. reason .. "\n")
    os.exit(1)
  end

  img.src = png
  return img
end
