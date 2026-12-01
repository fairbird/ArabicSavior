#!/usr/bin/python
# -*- coding: utf-8 -*-

from Components.Language import language
from Tools.Directories import resolveFilename, SCOPE_PLUGINS
import gettext
import sys

PluginLanguageDomain = "ArabicSavior"
PluginLanguagePath = "Extensions/ArabicSavior/locale"

def localeInit():
	gettext.bindtextdomain(PluginLanguageDomain, resolveFilename(SCOPE_PLUGINS, PluginLanguagePath))

def native_text(value):
	# DreamOS Python 2 SWIG expects UTF-8 bytes; Python 3 expects str.
	if sys.version_info[0] == 2:
		if isinstance(value, unicode):
			return value.encode("utf-8")
		return value if isinstance(value, str) else str(value)
	if isinstance(value, bytes):
		return value.decode("utf-8", "replace")
	return value if isinstance(value, str) else str(value)


def _(txt):
	txt = native_text(txt)
	t = gettext.dgettext(PluginLanguageDomain, txt)
	if t == txt:
		t = gettext.gettext(txt)
	return native_text(t)

localeInit()
language.addCallback(localeInit)
