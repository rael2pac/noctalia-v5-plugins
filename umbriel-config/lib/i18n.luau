--!nonstrict
-- Tradução pt-BR em tempo de execução para o plugin da Noctalia.
-- O app autónomo traduz no Python (umbriel_core/i18n.py); o plugin corre na Noctalia, por isso faz o
-- mesmo aqui: carrega i18n_pt_BR.json e traduz as propriedades visíveis da árvore antes de a mostrar.
local M = {}

local loaded = false
local exact, values, fragments, cache = {}, {}, {}, {}

local function join(dir, name)
  return (dir:gsub("/+$", "")) .. "/" .. name
end

local function load()
  loaded = true
  local dir = (noctalia.pluginDir and noctalia.pluginDir()) or "."
  local backends = { noctalia.readFile }
  local text
  for _, read in ipairs(backends) do
    if read then
      local ok, content = pcall(read, join(dir, "umbriel_core/i18n_pt_BR.json"))
      if ok and type(content) == "string" and content ~= "" then
        text = content
        break
      end
    end
  end
  if not text or not (noctalia.json and noctalia.json.decode) then return end
  local ok, doc = pcall(noctalia.json.decode, text)
  if not ok or type(doc) ~= "table" then return end
  exact = doc.strings or {}
  fragments = doc.fragments or {}
  for _, value in pairs(exact) do
    if type(value) == "string" then values[value] = true end
  end
end

local function replace_all(text, find, repl)
  if find == "" then return text end
  local out, from = {}, 1
  while true do
    local first, last = string.find(text, find, from, true)
    if not first then break end
    out[#out + 1] = string.sub(text, from, first - 1)
    out[#out + 1] = repl
    from = last + 1
  end
  out[#out + 1] = string.sub(text, from)
  return table.concat(out)
end

-- Traduz uma string: primeiro procura exata, depois aplica os fragmentos conhecidos.
function M.tr(text)
  if type(text) ~= "string" or text == "" then return text end
  if not loaded then load() end
  local hit = cache[text]
  if hit ~= nil then return hit end
  local out = exact[text]
  if out == nil then
    if values[text] then
      out = text  -- já é um valor traduzido (por exemplo, vindo do meta)
    else
      out = text
      for _, fragment in ipairs(fragments) do
        local repl = exact[fragment]
        if repl and string.find(out, fragment, 1, true) then
          out = replace_all(out, fragment, repl)
        end
      end
    end
  end
  cache[text] = out
  return out
end

local function translate_node(node)
  if type(node) ~= "table" then return node end
  local props = node.props
  if type(props) == "table" then
    for _, key in ipairs({ "text", "tooltip", "placeholder", "label" }) do
      local value = props[key]
      if type(value) == "string" then props[key] = M.tr(value) end
    end
    local options = props.options
    if type(options) == "table" then
      for index, value in ipairs(options) do
        if type(value) == "string" then options[index] = M.tr(value) end
      end
    end
  end
  local children = node.children
  if type(children) == "table" then
    for _, child in ipairs(children) do translate_node(child) end
  end
  return node
end

function M.translateTree(tree) return translate_node(tree) end

return M
