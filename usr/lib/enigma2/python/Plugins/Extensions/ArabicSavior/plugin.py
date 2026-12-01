# -*- coding: utf-8 -*-
# ArabicSavior - Arabic font manager for Enigma2.

import os
import sys
import traceback
from datetime import datetime

from . import _
from .compat import PY3
from .Console import Console
from .FontUtils import isArabicFont, scanArabicFonts
from .SystemFonts import ArabicSystemFonts
from .OnlineFonts import ArabicFontsOnline

from Components.ConfigList import ConfigListScreen
from Components.config import (config, ConfigSubsection, ConfigEnableDisable,
    ConfigSelection, ConfigYesNo, getConfigListEntry, configfile, ConfigText)
from Components.Label import Label
from Components.Sources.StaticText import StaticText
from Components.ActionMap import ActionMap
from GlobalActions import globalActionMap
from Plugins.Plugin import PluginDescriptor
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.Standby import TryQuitMainloop
from Tools.Directories import resolveFilename, SCOPE_PLUGINS
from enigma import getDesktop, addFont, eActionMap, eRCInput, eTimer, gFont
from twisted.web.client import getPage

try:
    from keymapparser import readKeymap
except Exception:
    from Components.ActionMap import loadKeymap as readKeymap

def DreamOS():
    return os.path.exists("/var/lib/dpkg/status")
    
PLUGINPATH = resolveFilename(SCOPE_PLUGINS, "Extensions/ArabicSavior")
FONTSDIR = os.path.join(PLUGINPATH, "fonts")
FONT_SELECTION_FILE = "/etc/enigma2/ArabicSavior-font.txt"
PREVIEW_TEXT = _("بسم الله الرحمن الرحيم") if DreamOS() else _("بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ")
PREVIEW_ALIAS = "ArabicSaviorPreview"


def trace_error():
    try:
        traceback.print_exc(file=sys.stdout)
        handle = open("/tmp/ArabicSavior.log", "a")
        try:
            traceback.print_exc(file=handle)
        finally:
            handle.close()
    except Exception:
        pass


def logdata(label_name="", data=None):
    try:
        handle = open("/tmp/ArabicSavior.log", "a")
        try:
            handle.write("%s : %s\n" % (str(label_name), str(data)))
        finally:
            handle.close()
    except Exception:
        trace_error()


def dellog():
    try:
        if os.path.exists("/tmp/ArabicSavior.log"):
            os.remove("/tmp/ArabicSavior.log")
    except Exception:
        pass


def getversioninfo():
    currversion = "1.0"
    version_file = resolveFilename(SCOPE_PLUGINS, "Extensions/ArabicSavior/version")
    if os.path.exists(version_file):
        try:
            handle = open(version_file, "r")
            try:
                for line in handle:
                    if "version" in line:
                        currversion = line.split("=", 1)[1].strip()
            finally:
                handle.close()
        except Exception:
            pass
    return currversion

VER = getversioninfo()


def _read_saved_system_font():
    try:
        handle = open(FONT_SELECTION_FILE, "r")
        try:
            filename = handle.readline().strip()
        finally:
            handle.close()
        if filename and isArabicFont(filename):
            return filename
    except Exception:
        pass
    return None


def _write_saved_system_font(filename):
    try:
        handle = open(FONT_SELECTION_FILE, "w")
        try:
            handle.write(filename + "\n")
        finally:
            handle.close()
    except Exception as error:
        logdata("save system font path", error)


def _load_fonts():
    result = []
    try:
        if os.path.isdir(FONTSDIR):
            for name in os.listdir(FONTSDIR):
                if os.path.splitext(name)[1].lower() not in (".ttf", ".otf"):
                    continue
                filename = os.path.join(FONTSDIR, name)
                if isArabicFont(filename):
                    result.append((filename, os.path.splitext(name)[0]))
    except Exception as error:
        logdata("load fonts", error)
    saved_font = _read_saved_system_font()
    if saved_font:
        result.append((saved_font, os.path.splitext(os.path.basename(saved_font))[0]))
    result.sort(key=lambda item: item[1].lower())
    if not result:
        fallback = os.path.join(FONTSDIR, "font_default.otf")
        if os.path.isfile(fallback):
            result.append((fallback, "font_default"))
    return result


fonts = _load_fonts()
DEFAULTFont = os.path.join(FONTSDIR, "font_default.otf")
if not os.path.isfile(DEFAULTFont):
    DEFAULTFont = fonts[0][0] if fonts else ""

config.ArabicSavior = ConfigSubsection()
config.ArabicSavior.active = ConfigEnableDisable(default=True)
config.ArabicSavior.updateonline = ConfigYesNo(default=True)
config.ArabicSavior.fonts = ConfigSelection(default=DEFAULTFont, choices=fonts)
config.ArabicSavior.keyname_enable = ConfigYesNo(default=False)
config.ArabicSavior.keyname = ConfigText(default="KEY_TEXT")

FONTSTYPE = config.ArabicSavior.fonts.value


def _desktop_size():
    size = getDesktop(0).size()
    return size.width(), size.height()


def _build_setup_skin():
    width, height = _desktop_size()
    ref_w = 2560.0 if max(width, height) > 1920 else 1920.0
    ref_h = 1440.0 if max(width, height) > 1920 else 1080.0
    scale = max(0.55, min(float(width) / ref_w, float(height) / ref_h))
    panel_width = int(min(width * 0.72, (1140.0 * (ref_w / 1920.0)) * scale))
    panel_height = int(min(height * 0.49, (460.0 * (ref_h / 1080.0)) * scale))
    panel_x = (width - panel_width) // 2
    panel_y = int(height * 0.16)
    margin = int(26 * scale * (ref_w / 1920.0))
    panel_title_h = int(58 * scale * (ref_h / 1080.0))
    list_y = panel_y + panel_title_h + int(10 * scale * (ref_h / 1080.0))
    list_h = panel_height - panel_title_h - int(20 * scale * (ref_h / 1080.0))
    row_h = max(40, int(56 * scale * (ref_h / 1080.0)))
    header_y = int(22 * scale * (ref_h / 1080.0))
    header_h = int(54 * scale * (ref_h / 1080.0))
    brand_x = int(46 * scale * (ref_w / 1920.0))
    brand_w = int(width * 0.54)
    time_w = int(320 * scale * (ref_w / 1920.0))
    time_x = width - time_w - int(46 * scale * (ref_w / 1920.0))
    date_y = header_y + header_h + int(2 * scale * (ref_h / 1080.0))
    divider_y = int(124 * scale * (ref_h / 1080.0))
    button_margin = int(32 * scale * (ref_w / 1920.0))
    button_gap = int(18 * scale * (ref_w / 1920.0))
    button_y = height - int(74 * scale * (ref_h / 1080.0))
    button_h = int(52 * scale * (ref_h / 1080.0))
    button_w = int((width - button_margin * 2 - button_gap * 3) / 4)
    preview_x = int(width * 0.02)
    preview_y = int(height * 0.67)
    preview_w = int(width * 0.96)
    preview_h = max(int(128 * scale * (ref_h / 1080.0)), button_y - preview_y - int(10 * scale * (ref_h / 1080.0)))
    title_font = max(26, int(44 * scale * (ref_h / 1080.0)))
    version_font = max(20, int(30 * scale * (ref_h / 1080.0)))
    clock_font = max(28, int(48 * scale * (ref_h / 1080.0)))
    date_font = max(19, int(30 * scale * (ref_h / 1080.0)))
    panel_font = max(24, int(38 * scale * (ref_h / 1080.0)))
    config_font = max(22, int(32 * scale * (ref_h / 1080.0)))
    preview_font = max(54, int(104 * scale * (ref_h / 1080.0)))
    button_font = max(28, int(40 * scale * (ref_h / 1080.0)))
    skin = '''<screen name="ArabicSaviorSetup" position="0,0" size="%d,%d" title="منقذ اللغة العربية" backgroundColor="#16000000" flags="wfNoBorder">
<widget name="brand" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#FFFFFF" backgroundColor="#16000000" transparent="1" valign="center" zPosition="1" />
<widget name="version" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#9BB0C7" backgroundColor="#16000000" transparent="1" valign="center" zPosition="1" />
<widget name="clock" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#FFFFFF" backgroundColor="#16000000" transparent="1" halign="right" valign="center" zPosition="1" />
<widget name="date" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#38BDF8" backgroundColor="#16000000" transparent="1" halign="right" valign="center" zPosition="1" />
<eLabel position="%d,%d" size="%d,2" backgroundColor="#243447" zPosition="2" />
<eLabel position="%d,%d" size="%d,%d" backgroundColor="#3B4F65" zPosition="1" />
<eLabel position="%d,%d" size="%d,%d" backgroundColor="#141C26" zPosition="2" />
<eLabel position="%d,%d" size="%d,2" backgroundColor="#2C3E52" zPosition="3" />
<widget name="paneltitle" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#F8FAFC" backgroundColor="#1B2634" halign="center" valign="center" zPosition="3" />
<widget name="config" position="%d,%d" size="%d,%d" font="Regular;%d" secondfont="Regular;%d" itemHeight="%d" backgroundColor="#141C26" foregroundColor="#E2E8F0" selectionColor="#FF4B5563" scrollbarMode="showOnDemand" transparent="0" zPosition="4" />
<widget name="preview" position="%d,%d" size="%d,%d" font="ArabicSaviorPreview;%d" foregroundColor="#FFFFFF" backgroundColor="#16000000" transparent="1" halign="center" valign="center" zPosition="2" />
<widget source="key_red" position="%d,%d" size="%d,%d" render="Label" font="Regular;%d" foregroundColor="#FFFFFF" backgroundColor="#991B1B" transparent="0" halign="center" valign="center" zPosition="3" />
<widget source="key_green" position="%d,%d" size="%d,%d" render="Label" font="Regular;%d" foregroundColor="#FFFFFF" backgroundColor="#15803D" transparent="0" halign="center" valign="center" zPosition="3" />
<widget source="key_yellow" position="%d,%d" size="%d,%d" render="Label" font="Regular;%d" foregroundColor="#FFFFFF" backgroundColor="#D4A000" transparent="0" halign="center" valign="center" zPosition="3" />
<widget source="key_blue" position="%d,%d" size="%d,%d" render="Label" font="Regular;%d" foregroundColor="#FFFFFF" backgroundColor="#1D4ED8" transparent="0" halign="center" valign="center" zPosition="3" />
</screen>''' % (
        width, height,
        brand_x, header_y, brand_w, header_h, title_font,
        brand_x, header_y + header_h - int(2 * scale * (ref_h / 1080.0)), brand_w, int(34 * scale * (ref_h / 1080.0)), version_font,
        time_x, header_y, time_w, header_h, clock_font,
        time_x, date_y, time_w, int(34 * scale * (ref_h / 1080.0)), date_font,
        brand_x, divider_y, width - brand_x * 2,
        panel_x, panel_y, panel_width, panel_height,
        panel_x + 2, panel_y + 2, panel_width - 4, panel_height - 4,
        panel_x + 2, panel_y + panel_title_h, panel_width - 4,
        panel_x + 2, panel_y + 2, panel_width - 4, panel_title_h - 2, panel_font,
        panel_x + margin, list_y, panel_width - margin * 2, list_h, config_font, max(20, config_font - 2), row_h,
        preview_x, preview_y, preview_w, preview_h, preview_font,
        button_margin, button_y, button_w, button_h, button_font,
        button_margin + (button_w + button_gap), button_y, button_w, button_h, button_font,
        button_margin + (button_w + button_gap) * 2, button_y, button_w, button_h, button_font,
        button_margin + (button_w + button_gap) * 3, button_y, button_w, button_h, button_font
    )

    if DreamOS():
        import re
        def clean_list_widget(match):
            return re.sub(r' (?:font|secondfont|selectionColor)="[^"]*"', '', match.group(0))
        skin = re.sub(r'<widget name="(?:config|list)"[^>]*>', clean_list_widget, skin)
    return skin


class KeyCaptureScreen(Screen):
    def __init__(self, session):
        Screen.__init__(self, session)
        width, height = _desktop_size()
        scale = max(0.65, min(float(width) / 1920.0, float(height) / 1080.0))
        win_w = int(560 * scale)
        win_h = int(120 * scale)
        self.skin = '''<screen position="center,center" size="%d,%d" title="اضغط الزر المراد تعيينه" backgroundColor="#E5232C37" flags="wfNoBorder">
<widget name="label" position="10,10" size="%d,%d" font="Regular;%d" foregroundColor="#00FFFFFF" halign="center" valign="center" />
</screen>''' % (win_w, win_h, win_w - 20, win_h - 20, max(18, int(27 * scale)))
        self["label"] = Label(_("اضغط أي زر من الريموت ..."))
        self.key_caught = False
        self["actions"] = ActionMap(["SetupActions", "WizardActions", "MenuActions"], {
            "cancel": self.close,
            "ok": self.dummy,
            "up": self.dummy,
            "down": self.dummy,
            "left": self.dummy,
            "right": self.dummy
        }, -100)
        self.onFirstExecBegin.append(self.startHook)
        self.onClose.append(self.stopHook)

    def dummy(self):
        return 1

    def startHook(self):
        try:
            self.hook_slot = eActionMap.getInstance().bindAction("", -2147483648, self.keyPressed)
        except Exception:
            pass

    def stopHook(self):
        try:
            if hasattr(self, "hook_slot"):
                self.hook_slot = None
                eActionMap.getInstance().unbindAction("", self.keyPressed)
        except Exception:
            pass

    def keyPressed(self, key, flag):
        if flag == 1:
            keyname = self.resolveKeyName(key)
            if keyname:
                if keyname in ("KEY_EXIT", "KEY_ESC"):
                    self.close(None)
                    return 1
                if not self.key_caught:
                    self.key_caught = True
                    self.close(keyname)
                    return 1
        return 1

    def resolveKeyName(self, key):
        try:
            from keyids import KEYIDS
            for name, key_id in KEYIDS.items():
                if key_id == key:
                    return name
        except Exception:
            pass
        try:
            rc = eRCInput.getInstance()
            if hasattr(rc, "getLabel"):
                return rc.getLabel(key)
            if hasattr(rc, "getKeyName"):
                return rc.getKeyName(key)
        except Exception:
            pass
        return None


class ArabicSaviorSetup(ConfigListScreen, Screen):
    skin = _build_setup_skin()

    def __init__(self, session):
        dellog()
        Screen.__init__(self, session)
        self.session = session
        self.skin = ArabicSaviorSetup.skin
        self.configChanged = False
        ConfigListScreen.__init__(self, [])

        self["brand"] = Label(_("منقذ اللغة العربية"))
        self["version"] = Label(_("Version %s") % VER)
        self["clock"] = Label("")
        self["date"] = Label("")
        self["paneltitle"] = Label(_("إعدادات المنقذ العربي"))
        self["preview"] = Label(PREVIEW_TEXT)
        self["preview_caption"] = Label(_("معاينة الخط العربي المختار"))
        self["key_red"] = StaticText(_("إلغاء"))
        self["key_green"] = StaticText(_("حفظ"))
        self["key_yellow"] = StaticText(_("تفعيل"))
        self["key_blue"] = StaticText(_("الإنترنت"))

        self.system_action = ConfigSelection(default="scan", choices=[("scan", _("بحث"))])
        self.online_action = ConfigSelection(default="online", choices=[("online", _("تصفح"))])
        self.capture_action = ConfigSelection(default="capture", choices=[("capture", _("تعيين"))])
        self.set_active = None
        self.set_updateonline = None
        self.set_keyname_enable = None
        self.set_fonts = None
        self.system_entry = None
        self.online_entry = None
        self.capture_entry = None

        self["actions"] = ActionMap(["OkCancelActions", "SetupActions", "ColorActions", "DirectionActions"], {
            "cancel": self.keyClose,
            "red": self.keyClose,
            "green": self.keySave,
            "yellow": self.activate,
            "blue": self.openOnlineFonts,
            "left": self.keyLeft,
            "right": self.keyRight,
            "ok": self.openSelectedAction
        }, -2)

        self.set_active_value = config.ArabicSavior.active.value
        self.set_keyname_value = config.ArabicSavior.keyname.value
        self.set_fonts_value = config.ArabicSavior.fonts.value
        self.new_version = VER
        self.clock_timer = eTimer()
        try:
            self.clock_timer.callback.append(self.updateClock)
        except Exception:
            try:
                self.clock_timer.timeout.connect(self.updateClock)
            except Exception:
                pass

        self.createConfigList()
        try:
            self["config"].onSelectionChanged.append(self._on_selection_changed)
        except Exception:
            pass
        self.onLayoutFinish.append(self.startClock)
        self.onLayoutFinish.append(self.setWindowTitle)
        self.onClose.append(self.stopClock)
        self.updatePreview()

    def keyOk(self):
        self.openSelectedAction()

    def startClock(self):
        self.updateClock()
        try:
            self.clock_timer.start(1000, False)
        except Exception:
            pass

    def stopClock(self):
        try:
            self.clock_timer.stop()
        except Exception:
            pass

    def updateClock(self):
        now = datetime.now()
        weekdays = [_("الاثنين"), _("الثلاثاء"), _("الأربعاء"), _("الخميس"), _("الجمعة"), _("السبت"), _("الأحد")]
        months = [_("يناير"), _("فبراير"), _("مارس"), _("أبريل"), _("مايو"), _("يونيو"), _("يوليو"), _("أغسطس"), _("سبتمبر"), _("أكتوبر"), _("نوفمبر"), _("ديسمبر")]
        self["clock"].setText(now.strftime("%H:%M"))
        self["date"].setText("%s %d %s %d" % (weekdays[now.weekday()], now.day, months[now.month - 1], now.year))

    def setWindowTitle(self):
        self.setTitle(_("منقذ اللغة العربية إصدار %s") % VER)
        if config.ArabicSavior.updateonline.value:
            self.checkupdates()

    def createConfigList(self):
        self.configChanged = True
        self.set_active = getConfigListEntry(_("تفعيل وتعطيل المنقذ العربي"), config.ArabicSavior.active)
        self.set_updateonline = getConfigListEntry(_("تفعيل وتعطيل خاصية التحديث المباشر"), config.ArabicSavior.updateonline)
        self.set_keyname_enable = getConfigListEntry(_("تفعيل وتعطيل خاصية الزر السريع"), config.ArabicSavior.keyname_enable)
        self.set_fonts = getConfigListEntry(_("اختيار الخط العربي - يمين/يسار"), config.ArabicSavior.fonts)
        self.system_entry = getConfigListEntry(_("ok البحث عن الخطوط العربية في النظام - أضغط"), self.system_action)
        self.online_entry = getConfigListEntry(_("ok تصفح وتحميل خطوط عربية جديدة من الإنترنت - أضغط"), self.online_action)

        entries = [self.set_active, self.set_updateonline, self.set_keyname_enable,
                   self.set_fonts, self.system_entry, self.online_entry]
        self.capture_entry = None
        if config.ArabicSavior.keyname_enable.value:
            self.capture_entry = getConfigListEntry(_("تعيين زر الريموت للزر السريع"), self.capture_action)
            entries.insert(3, self.capture_entry)
        self["config"].list = entries
        try:
            self["config"].l.setList(entries)
        except Exception:
            pass

    def _preview_font_size(self):
        width, height = _desktop_size()
        ref_w = 2560.0 if max(width, height) > 1920 else 1920.0
        ref_h = 1440.0 if max(width, height) > 1920 else 1080.0
        scale = max(0.55, min(float(width) / ref_w, float(height) / ref_h))
        return max(54, int(104 * scale * (ref_h / 1080.0)))

    def _apply_preview_font(self, filename, font_size):
        if filename and os.path.isfile(filename):
            addFont(filename, PREVIEW_ALIAS, 100, 1)
            if self["preview"].instance:
                self["preview"].instance.setFont(gFont(PREVIEW_ALIAS, font_size))
        self["preview"].setText(PREVIEW_TEXT)

    def updatePreview(self):
        try:
            self._apply_preview_font(config.ArabicSavior.fonts.value, self._preview_font_size())
        except Exception as error:
            logdata("preview font", error)

    def _on_selection_changed(self):
        current = self["config"].getCurrent()
        if current and current[1] is config.ArabicSavior.fonts:
            self.updatePreview()

    def keyLeft(self):
        ConfigListScreen.keyLeft(self)
        current = self["config"].getCurrent()
        if current and current[1] is config.ArabicSavior.keyname_enable:
            self.createConfigList()
        elif current and current[1] is config.ArabicSavior.fonts:
            self.updatePreview()

    def keyRight(self):
        ConfigListScreen.keyRight(self)
        current = self["config"].getCurrent()
        if current and current[1] is config.ArabicSavior.keyname_enable:
            self.createConfigList()
        elif current and current[1] is config.ArabicSavior.fonts:
            self.updatePreview()

    def openSelectedAction(self):
        current = self["config"].getCurrent()
        if not current:
            return
        elem = current[1] if isinstance(current, (list, tuple)) and len(current) > 1 else current
        if elem == self.system_action or elem is self.system_action:
            self.session.openWithCallback(self.systemFontSelected, ArabicSystemFonts)
        elif elem == self.online_action or elem is self.online_action:
            self.openOnlineFonts()
        elif elem == self.capture_action or elem is self.capture_action:
            self.captureKey()
        else:
            self.keySave()

    def openOnlineFonts(self):
        self.session.openWithCallback(self.onlineFontDownloaded, ArabicFontsOnline)

    def refreshFontChoices(self, selected=None):
        global fonts
        fonts = _load_fonts()
        if selected and os.path.isfile(selected):
            label = os.path.splitext(os.path.basename(selected))[0]
            if selected not in [item[0] for item in fonts]:
                fonts.append((selected, label))
                fonts.sort(key=lambda item: item[1].lower())
        try:
            config.ArabicSavior.fonts.setChoices(fonts, default=DEFAULTFont)
        except TypeError:
            try:
                config.ArabicSavior.fonts.setChoices(fonts)
            except Exception:
                pass
        except Exception:
            pass
        if selected and selected in [item[0] for item in fonts]:
            config.ArabicSavior.fonts.value = selected
        self.createConfigList()
        self.updatePreview()

    def systemFontSelected(self, filename=None):
        if filename:
            if isArabicFont(filename):
                _write_saved_system_font(filename)
                self.refreshFontChoices(filename)
                self["preview_caption"].setText(_("تم اختيار خط النظام: %s") % os.path.basename(filename))
            else:
                self.session.open(MessageBox, _("الملف المحدد لا يحتوي على تغطية عربية كافية"), MessageBox.TYPE_ERROR, timeout=5)
        else:
            try:
                config.ArabicSavior.fonts.value = self.set_fonts_value
                self._apply_preview_font(self.set_fonts_value, self._preview_font_size())
            except Exception as error:
                logdata("restore font after system cancel", error)

    def onlineFontDownloaded(self, filename=None):
        if filename:
            self.refreshFontChoices(filename)
            self["preview_caption"].setText(_("تم تنزيل الخط: %s") % os.path.basename(filename))
        else:
            try:
                config.ArabicSavior.fonts.value = self.set_fonts_value
                self._apply_preview_font(self.set_fonts_value, self._preview_font_size())
            except Exception as error:
                logdata("restore font after online cancel", error)

    def captureKey(self):
        if config.ArabicSavior.keyname_enable.value:
            self.session.openWithCallback(self.keyCaptured, KeyCaptureScreen)
        else:
            self.session.open(MessageBox, _("فعّل خاصية الزر السريع أولاً"), MessageBox.TYPE_INFO, timeout=4)

    def keyCaptured(self, keyname=None):
        if keyname:
            config.ArabicSavior.keyname.value = keyname
            config.ArabicSavior.keyname.save()
            self.keySave()
            self.createConfigList()

    def _refresh_widgets_font(self, font_alias="ArabicFont", font_size=24):
        try:
            new_font = gFont(font_alias, font_size)
            for widget in self.values():
                try:
                    if hasattr(widget, "setFont"):
                        widget.setFont(new_font)
                    if hasattr(widget, "instance") and widget.instance and hasattr(widget.instance, "setFont"):
                        widget.instance.setFont(new_font)
                    if hasattr(widget, "invalidate"):
                        widget.invalidate()
                except Exception:
                    pass
            if hasattr(self, "doLayout"):
                try:
                    self.doLayout()
                except Exception:
                    pass
        except Exception as error:
            logdata("refresh widgets font", error)

    def applyFont(self):
        global FONTSTYPE
        FONTSTYPE = config.ArabicSavior.fonts.value
        if not FONTSTYPE or not os.path.isfile(FONTSTYPE):
            raise IOError("Selected Arabic font was not found")
        for alias in ("ArabicFont", "Regular"):
            try:
                addFont(FONTSTYPE, alias, 100, 1)
            except Exception:
                try:
                    addFont(FONTSTYPE, alias, 100)
                except Exception:
                    pass
        self._refresh_widgets_font("ArabicFont", 24)
        logdata("activate", "Arabic font applied live: %s" % FONTSTYPE)

    def activate(self):
        try:
            if config.ArabicSavior.active.value:
                self.applyFont()
                self["preview_caption"].setText(_("تم تفعيل البلجن والخط المختار"))
            else:
                _set_plugin_active_state(False)
                self._refresh_widgets_font("Regular", 24)
                self["preview_caption"].setText(_("تم تعطيل عمل البلجن"))
        except Exception as error:
            logdata("activate", error)
            self.session.open(MessageBox, _("تعذر تحديث حالة البلجن: %s") % error, MessageBox.TYPE_ERROR, timeout=5)

    def keySave(self):
        global FONTSTYPE
        for item in self["config"].list:
            try:
                item[1].save()
            except Exception:
                pass
        configfile.save()
        FONTSTYPE = config.ArabicSavior.fonts.value
        if config.ArabicSavior.active.value:
            if FONTSTYPE and os.path.isfile(FONTSTYPE):
                try:
                    self.applyFont()
                except Exception as error:
                    logdata("save font activation", error)
        else:
            _set_plugin_active_state(False)
            self._refresh_widgets_font("Regular", 24)
        try:
            if os.path.exists("/usr/lib64/enigma2/python/Plugins/Extensions/ArabicSavior/keymap.xml"):
                keymap_path = "/usr/lib64/enigma2/python/Plugins/Extensions/ArabicSavior/keymap.xml"
            else:
                keymap_path = "/usr/lib/enigma2/python/Plugins/Extensions/ArabicSavior/keymap.xml"
            keyfile = open(keymap_path, "w")
            try:
                keyfile.write('<keymap>\n\t<map context="GlobalActions">\n\t\t<key id="%s" mapto="ArabicSavior" flags="m" />\n\t</map>\n</keymap>' % config.ArabicSavior.keyname.value)
            finally:
                keyfile.close()
        except Exception as error:
            logdata("keySave keymap error", error)
        self.set_active_value = config.ArabicSavior.active.value
        self.set_fonts_value = config.ArabicSavior.fonts.value
        self.set_keyname_value = config.ArabicSavior.keyname.value
        self["preview_caption"].setText(_("تم حفظ وتفعيل الخط مباشرة"))
        self.close(True)


    def restart(self, answer=None):
        if answer:
            restartEnigma(self.session, answer)
            return
        self.close(True)

    def keyClose(self):
        for item in self["config"].list:
            try:
                item[1].cancel()
            except Exception:
                pass
        try:
            config.ArabicSavior.fonts.value = self.set_fonts_value
            self._apply_preview_font(self.set_fonts_value, self._preview_font_size())
        except Exception as error:
            logdata("restore font on cancel", error)
        self.close()

    def checkupdates(self):
        try:
            url = b"https://raw.githubusercontent.com/fairbird/ArabicSavior/main/installer.sh"
            getPage(url, timeout=10).addCallback(self.parseData).addErrback(self.errBack)
        except Exception as error:
            logdata("checkupdates", error)

    def errBack(self, error=None):
        logdata("update check error", error)
        return error

    def parseData(self, data):
        try:
            if PY3:
                data = data.decode("utf-8")
            else:
                data = data.encode("utf-8")
            for line in data.split("\n"):
                if line.startswith("version"):
                    self.new_version = line.split("=", 1)[1].strip()
            logdata("Current version", VER)
            logdata("New version", self.new_version)
            if float(VER) >= float(self.new_version):
                logdata("Updates", "No new version available")
            else:
                self.session.openWithCallback(self.install, MessageBox,
                    _("يتوفر إصدار جديد %s.\n\nهل تريد تثبيته الآن؟") % self.new_version,
                    MessageBox.TYPE_YESNO)
        except Exception as error:
            logdata("parse update version", error)

    def install(self, answer=False):
        try:
            if answer:
                command = "wget https://raw.githubusercontent.com/fairbird/ArabicSavior/main/installer.sh -O - | /bin/sh"
                self.session.open(Console, title=_("Installing last update, enigma will be started after install"),
                                  cmdlist=[command], finishedCallback=self.myCallback, closeOnSuccess=False)
        except Exception:
            trace_error()

    def myCallback(self, result=None):
        return


def restartEnigma(session, answer=None):
    if answer:
        session.open(TryQuitMainloop, 3)


def _set_plugin_active_state(enabled, font_path=None):
    config.ArabicSavior.active.value = bool(enabled)
    config.ArabicSavior.active.save()
    configfile.save()
    if enabled:
        selected = font_path or config.ArabicSavior.fonts.value
        if selected and os.path.isfile(selected):
            for alias in ("ArabicFont", "Regular"):
                try:
                    addFont(selected, alias, 100, 1)
                except Exception:
                    try:
                        addFont(selected, alias, 100)
                    except Exception:
                        pass
    else:
        default_font = DEFAULTFont if DEFAULTFont and os.path.isfile(DEFAULTFont) else None
        if default_font:
            for alias in ("ArabicFont", "Regular"):
                try:
                    addFont(default_font, alias, 100, 1)
                except Exception:
                    try:
                        addFont(default_font, alias, 100)
                    except Exception:
                        pass

def panic(session, **kwargs):
    global FONTSTYPE
    try:
        FONTSTYPE = config.ArabicSavior.fonts.value
        if FONTSTYPE not in [item[0] for item in fonts]:
            FONTSTYPE = DEFAULTFont
        config.ArabicSavior.active.value = True
        config.ArabicSavior.active.save()
        config.ArabicSavior.fonts.value = FONTSTYPE
        config.ArabicSavior.fonts.save()
        configfile.save()
        addFont(FONTSTYPE, "ArabicFont", 100, 1)
        logdata("panic", "quick activation applied")
        session.openWithCallback(lambda answer: restartEnigma(session, answer), MessageBox,
            _("تم تفعيل الإعدادات السريعة بنجاح\n\nهل تريد إعادة تشغيل الانجيما الآن؟"), MessageBox.TYPE_YESNO)
    except Exception as error:
        logdata("panic", error)
        session.open(MessageBox, _("حدث خطأ أثناء التفعيل السريع"), MessageBox.TYPE_ERROR, timeout=4)


def main(session, **kwargs):
    session.open(ArabicSaviorSetup)


def sessionstart(reason, session=None, **kwargs):
    if reason == 0 and session is not None:
        if config.ArabicSavior.keyname_enable.value:
            try:
                keymap = resolveFilename(SCOPE_PLUGINS, "Extensions/ArabicSavior/keymap.xml")
                readKeymap(keymap)
                globalActionMap.actions["ArabicSavior"] = lambda: panic(session)
            except Exception as error:
                logdata("sessionstart keymap", error)
        if config.ArabicSavior.active.value:
            try:
                _set_plugin_active_state(True, config.ArabicSavior.fonts.value)
                logdata("sessionstart", "Arabic font activated")
            except Exception as error:
                logdata("sessionstart font", error)
        else:
            try:
                _set_plugin_active_state(False)
                logdata("sessionstart", "ArabicSavior disabled")
            except Exception as error:
                logdata("sessionstart disable", error)


def Plugins(**kwargs):
    result = []
    result.append(PluginDescriptor(where=[PluginDescriptor.WHERE_SESSIONSTART], fnc=sessionstart))
    result.append(PluginDescriptor(icon="icon.png", name=_("منقذ اللغة العربية"),
        description=_("إصلاح اللغة العربية والخطوط"), where=PluginDescriptor.WHERE_PLUGINMENU, fnc=main))
    result.append(PluginDescriptor(name=_("منقذ اللغة العربية - تفعيل سريع"),
        description=_("تفعيل آخر إعدادات الخط بسرعة"), where=PluginDescriptor.WHERE_EXTENSIONSMENU, fnc=panic))
    return result
