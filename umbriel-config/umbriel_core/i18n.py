"""Tradução local pt-BR da interface do Umbriel Settings (camada de exibição).

Os textos em inglês são traduzidos no momento de exibir; nada é reescrito no disco.
"""

import json
import os
import re

_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "i18n_pt_BR.json")

_data = None          # the loaded document
_map = {}             # exact english string -> portuguese
_fragments = []       # (compiled regex, replacement), longest first
_suffix_en = ""
_suffix_pt = ""


def _boundary(text, at_start):
    char = text[0] if at_start else text[-1]
    return r"(?<![A-Za-z0-9])" if (at_start and char.isalnum()) else ""


def _load():
    global _data, _map, _fragments, _suffix_en, _suffix_pt
    if _data is not None:
        return
    try:
        with open(_PATH, encoding="utf-8") as handle:
            _data = json.load(handle)
    except (OSError, ValueError):
        _data = {}
    if not isinstance(_data, dict):
        _data = {}
    _map = _data.get("strings") or {}
    _suffix_en = _data.get("suffix_en") or ""
    _suffix_pt = _data.get("suffix_pt") or ""
    compiled = []
    for fragment in _data.get("fragments") or []:
        replacement = _map.get(fragment)
        if not replacement:
            continue
        pattern = _boundary(fragment, True) + re.escape(fragment)
        if fragment and fragment[-1].isalnum():
            pattern += r"(?![A-Za-z0-9])"
        try:
            compiled.append((re.compile(pattern), replacement))
        except re.error:
            pass
    _fragments = compiled


def tr(text):
    """Traduz uma string da interface; devolve-a inalterada quando não há tradução."""
    if not isinstance(text, str) or not text:
        return text
    _load()
    hit = _map.get(text)
    if hit is not None:
        return hit
    for pattern, replacement in _fragments:
        if pattern.search(text):
            text = pattern.sub(replacement, text)
    return text


def help_text(text):
    """Traduz um texto de ajuda, tratando o sufixo padrão das opções sem valor definido."""
    if not isinstance(text, str) or not text:
        return text
    _load()
    if _suffix_en and text.endswith(_suffix_en):
        return tr(text[: -len(_suffix_en)]) + _suffix_pt
    return tr(text)


def _tr_list(values):
    if not isinstance(values, list):
        return
    for index, value in enumerate(values):
        if isinstance(value, str):
            values[index] = tr(value)


def _translate_groups(groups):
    for group in groups or []:
        if not isinstance(group, dict):
            continue
        for key in ("title", "help"):
            if isinstance(group.get(key), str):
                group[key] = tr(group[key])


def _translate_field(field):
    if not isinstance(field, dict):
        return
    for key in ("label", "placeholder", "hint", "empty"):
        if isinstance(field.get(key), str):
            field[key] = tr(field[key])
    if isinstance(field.get("help"), str):
        field["help"] = help_text(field["help"])
    special = field.get("special")
    if isinstance(special, dict) and isinstance(special.get("label"), str):
        special["label"] = tr(special["label"])
    file_info = field.get("file")
    if isinstance(file_info, dict):
        for key in ("title", "label"):
            if isinstance(file_info.get(key), str):
                file_info[key] = tr(file_info[key])
    for key in ("choice_labels", "choice_help", "value_labels", "value_help",
                "key_labels", "key_help", "key_choice_labels", "key_choice_help"):
        _tr_list(field.get(key))
    # Índice de busca: mantém os termos em inglês e acrescenta os em português.
    label, help_value = field.get("label", ""), field.get("help", "")
    extra = f" {label} {help_value}".lower()
    if isinstance(field.get("search"), str):
        field["search"] = field["search"] + extra


def translate_meta(meta):
    """Traduz os campos de exibição do documento meta em inglês, no lugar."""
    if not isinstance(meta, dict):
        return meta
    for field in (meta.get("fields") or {}).values():
        _translate_field(field)
    for name, page in (meta.get("pages") or {}).items():
        if not isinstance(page, dict):
            continue
        if isinstance(page.get("help"), str):
            page["help"] = tr(page["help"])
        _translate_groups(page.get("groups"))
        alias = tr(name)
        if alias and alias != name:
            page["aliases"] = alias
    for editor in (meta.get("editors") or {}).values():
        if not isinstance(editor, dict):
            continue
        if isinstance(editor.get("title"), str):
            editor["title"] = tr(editor["title"])
        _translate_groups(editor.get("groups"))
    for section in meta.get("nav") or []:
        if isinstance(section, dict):
            for key in ("title", "help"):
                if isinstance(section.get(key), str):
                    section[key] = tr(section[key])
    for map_info in (meta.get("maps") or {}).values():
        if not isinstance(map_info, dict):
            continue
        if isinstance(map_info.get("title"), str):
            map_info["title"] = tr(map_info["title"])
        for example in map_info.get("examples") or []:
            if isinstance(example, dict) and isinstance(example.get("help"), str):
                example["help"] = tr(example["help"])
    categories = ((meta.get("actions") or {}).get("categories") or [])
    for category in categories:
        if not isinstance(category, list) or len(category) < 2:
            continue
        if isinstance(category[0], str):
            category[0] = tr(category[0])
        for item in category[1] or []:
            if isinstance(item, list) and len(item) > 1 and isinstance(item[1], str):
                item[1] = tr(item[1])
    return meta


def translate_tree(node):
    """Traduz as propriedades visíveis de uma árvore de interface, no lugar."""
    if not isinstance(node, dict):
        return node
    props = node.get("props")
    if isinstance(props, dict):
        for key in ("text", "tooltip", "placeholder", "label"):
            value = props.get(key)
            if isinstance(value, str):
                props[key] = tr(value)
        options = props.get("options")
        if isinstance(options, list):
            for index, value in enumerate(options):
                if isinstance(value, str):
                    options[index] = tr(value)
    children = node.get("children")
    if isinstance(children, list):
        for child in children:
            translate_tree(child)
    return node
