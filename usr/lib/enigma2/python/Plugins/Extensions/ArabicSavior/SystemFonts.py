# -*- coding: utf-8 -*-
# Arabic system-font browser. Uses no external Python packages.

import os
from datetime import datetime
from enigma import eTimer, getDesktop
from Components.Label import Label
from Components.MenuList import MenuList
from Components.Sources.StaticText import StaticText
from Components.ActionMap import ActionMap
from Tools.Directories import resolveFilename, SCOPE_PLUGINS
from Screens.Screen import Screen
from twisted.internet.threads import deferToThread

def DreamOS():
    return os.path.exists("/var/lib/dpkg/status")

from . import _
from .FontUtils import scanArabicFonts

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


def _skin():
    width = getDesktop(0).size().width()
    height = getDesktop(0).size().height()
    ref_w = 2560.0 if max(width, height) > 1920 else 1920.0
    ref_h = 1440.0 if max(width, height) > 1920 else 1080.0
    scale = max(0.55, min(float(width) / ref_w, float(height) / ref_h))
    panel_width = int(min(width * 0.72, (1140.0 * (ref_w / 1920.0)) * scale))
    panel_height = int(min(height * 0.54, (540.0 * (ref_h / 1080.0)) * scale))
    panel_x = (width - panel_width) // 2
    panel_y = int(height * 0.16)
    margin = int(26 * scale * (ref_w / 1920.0))
    panel_title_h = int(58 * scale * (ref_h / 1080.0))
    status_y = panel_y + panel_title_h + int(8 * scale * (ref_h / 1080.0))
    status_h = max(int(34 * scale * (ref_h / 1080.0)), int(38 * scale * (ref_h / 1080.0)))
    list_y = status_y + status_h + int(6 * scale * (ref_h / 1080.0))
    list_h = max(int(120 * scale * (ref_h / 1080.0)), panel_y + panel_height - list_y - int(14 * scale * (ref_h / 1080.0)))
    row_h = max(40, int(52 * scale * (ref_h / 1080.0)))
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
    button_h = int(64 * scale * (ref_h / 1080.0))
    button_y = height - button_h - int(18 * scale * (ref_h / 1080.0))
    button_w = int((width - button_margin * 2 - button_gap) / 2)
    title_font = max(26, int(44 * scale * (ref_h / 1080.0)))
    version_font = max(20, int(30 * scale * (ref_h / 1080.0)))
    clock_font = max(28, int(48 * scale * (ref_h / 1080.0)))
    date_font = max(19, int(30 * scale * (ref_h / 1080.0)))
    panel_font = max(24, int(38 * scale * (ref_h / 1080.0)))
    status_font = max(17, int(24 * scale * (ref_h / 1080.0)))
    list_font = max(21, int(30 * scale * (ref_h / 1080.0)))
    button_font = max(26, int(36 * scale * (ref_h / 1080.0)))
    skin = '''<screen name="ArabicSystemFonts" position="0,0" size="%d,%d" backgroundColor="#16000000" flags="wfNoBorder">
<widget name="brand" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#FFFFFF" backgroundColor="#16000000" transparent="1" valign="center" zPosition="1" />
<widget name="version" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#9BB0C7" backgroundColor="#16000000" transparent="1" valign="center" zPosition="1" />
<widget name="clock" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#FFFFFF" backgroundColor="#16000000" transparent="1" halign="right" valign="center" zPosition="1" />
<widget name="date" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#38BDF8" backgroundColor="#16000000" transparent="1" halign="right" valign="center" zPosition="1" />
<eLabel position="%d,%d" size="%d,2" backgroundColor="#243447" zPosition="2" />
<eLabel position="%d,%d" size="%d,%d" backgroundColor="#3B4F65" zPosition="1" />
<eLabel position="%d,%d" size="%d,%d" backgroundColor="#141C26" zPosition="2" />
<eLabel position="%d,%d" size="%d,2" backgroundColor="#2C3E52" zPosition="3" />
<widget name="title" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#F8FAFC" backgroundColor="#1B2634" halign="center" valign="center" zPosition="3" />
<widget name="status" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="#38BDF8" backgroundColor="#141C26" transparent="0" halign="center" valign="center" zPosition="3" />
<widget name="list" position="%d,%d" size="%d,%d" font="Regular;%d" itemHeight="%d" backgroundColor="#141C26" foregroundColor="#E2E8F0" selectionColor="#FF4B5563" scrollbarMode="showOnDemand" transparent="0" zPosition="4" />
<widget source="key_green" position="%d,%d" size="%d,%d" render="Label" font="Regular;%d" foregroundColor="#FFFFFF" backgroundColor="#15803D" transparent="0" halign="center" valign="center" zPosition="3" />
<widget source="key_red" position="%d,%d" size="%d,%d" render="Label" font="Regular;%d" foregroundColor="#FFFFFF" backgroundColor="#991B1B" transparent="0" halign="center" valign="center" zPosition="3" />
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
        panel_x + margin, status_y, panel_width - margin * 2, status_h, status_font,
        panel_x + margin, list_y, panel_width - margin * 2, list_h, list_font, row_h,
        button_margin, button_y, button_w, button_h, button_font,
        button_margin + button_w + button_gap, button_y, button_w, button_h, button_font
    )

    if DreamOS():
        import re
        def clean_list_widget(match):
            return re.sub(r' (?:font|secondfont|selectionColor)="[^"]*"', '', match.group(0))
        skin = re.sub(r'<widget name="(?:config|list)"[^>]*>', clean_list_widget, skin)
    return skin


class ArabicSystemFonts(Screen):
    def __init__(self, session):
        Screen.__init__(self, session)
        self.skin = _skin()
        self["brand"] = Label(_("منقذ اللغة العربية"))
        self["version"] = Label(_("Version %s") % VER)
        self["clock"] = Label("")
        self["date"] = Label("")
        self["title"] = Label(_("الخطوط العربية الموجودة في النظام"))
        self["status"] = Label(_("جارٍ فحص الخطوط العربية في النظام..."))
        self["list"] = MenuList([])
        self["key_green"] = StaticText(_("اختيار الخط"))
        self["key_red"] = StaticText(_("رجوع"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
            "ok": self.selectFont,
            "green": self.selectFont,
            "cancel": self.close,
            "red": self.close,
            "up": self["list"].up,
            "down": self["list"].down,
            "left": self["list"].pageUp,
            "right": self["list"].pageDown
        }, -1)
        self.fonts = []
        self.font_map = {}
        self.scan_deferred = None
        self.clock_timer = eTimer()
        try:
            self.clock_timer.callback.append(self.updateClock)
        except Exception:
            try:
                self.clock_timer.timeout.connect(self.updateClock)
            except Exception:
                pass
        self.onLayoutFinish.append(self.startClock)
        self.onLayoutFinish.append(self.startScan)
        self.onClose.append(self.stopClock)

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

    def startScan(self):
        if self.scan_deferred is not None:
            return
        self.scan_deferred = deferToThread(scanArabicFonts, "/")
        self.scan_deferred.addCallback(self.scanFinished)
        self.scan_deferred.addErrback(self.scanFailed)

    def scanFinished(self, result):
        self.scan_deferred = None
        self.fonts = result or []
        entries = []
        self.font_map = {}
        for filename, label in self.fonts:
            display = "%s   [%s]" % (label, filename)
            entries.append(display)
            self.font_map[display] = filename
        self["list"].setList(entries)
        self["status"].setText(_("تم العثور على %d خط عربي") % len(entries))
        if not entries:
            self["status"].setText(_("لم يتم العثور على خطوط عربية مدعومة"))

    def scanFailed(self, error):
        self.scan_deferred = None
        self["status"].setText(_("تعذر فحص الخطوط: %s") % error)
        return error

    def selectFont(self):
        current = self["list"].getCurrent()
        filename = self.font_map.get(current)
        if filename:
            self.close(filename)
