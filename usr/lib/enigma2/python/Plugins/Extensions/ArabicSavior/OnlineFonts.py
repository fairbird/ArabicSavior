# -*- coding: utf-8 -*-
# Online Arabic font browser. Fonts and licenses are served by Google Fonts.

import os
import shutil

from Components.config import ConfigSelection, getConfigListEntry
from Components.Label import Label
from Components.Sources.StaticText import StaticText
from Components.ActionMap import ActionMap
from Components.ConfigList import ConfigListScreen
from Tools.Directories import resolveFilename, SCOPE_PLUGINS
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from datetime import datetime
from enigma import addFont, eTimer, gFont, getDesktop
from twisted.web.client import getPage

from . import _
from .compat import PY3
from .FontUtils import isArabicFont

BRANDVU="/proc/stb/info/vumodel"
BLackHole="/usr/lib/enigma2/python/Blackhole"

def DreamOS():
    return os.path.exists("/var/lib/dpkg/status")

def OPENVIX():
    return os.path.exists("/usr/lib/enigma2/python/Plugins/SystemPlugins/ViX")

def BHVU():
    if os.path.exists(BRANDVU) and os.path.exists(BLackHole):
        return BHVU

def VTI():
    VTI = resolveFilename(SCOPE_PLUGINS, "SystemPlugins/VTIPanel/plugin.pyo")
    if os.path.exists(VTI):
        return VTI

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

PLUGINPATH = os.path.dirname(os.path.abspath(__file__))
FONTSDIR = os.path.join(PLUGINPATH, "fonts")
PREVIEW_TEXT = _("بسم الله الرحمن الرحيم") if (DreamOS() or VTI() or BHVU() or OPENVIX()) else _("بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ")
PREVIEW_ALIAS = "ArabicSaviorPreview"

# Static TTF files are used deliberately for compatibility with older FreeType builds.
# Each family was checked in Google Fonts METADATA.pb for the Arabic subset and OFL license.
FONT_CATALOG = [
    ("amiri", "Amiri", "Amiri-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/amiri/Amiri-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/amiri/OFL.txt"),
    ("tajawal", "Tajawal", "Tajawal-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/tajawal/Tajawal-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/tajawal/OFL.txt"),
    ("ibmplexsansarabic", "IBM Plex Sans Arabic", "IBMPlexSansArabic-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/ibmplexsansarabic/IBMPlexSansArabic-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/ibmplexsansarabic/OFL.txt"),
    ("almarai", "Almarai", "Almarai-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/almarai/Almarai-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/almarai/OFL.txt"),
    ("harmattan", "Harmattan", "Harmattan-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/harmattan/Harmattan-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/harmattan/OFL.txt"),
    ("scheherazadenew", "Scheherazade New", "ScheherazadeNew-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/scheherazadenew/ScheherazadeNew-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/scheherazadenew/OFL.txt"),
    ("mirza", "Mirza", "Mirza-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/mirza/Mirza-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/mirza/OFL.txt"),
    ("rakkas", "Rakkas", "Rakkas-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/rakkas/Rakkas-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/rakkas/OFL.txt"),
    ("zain", "Zain", "Zain-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/zain/Zain-Regular.ttf",
     "https://raw.githubusercontent.com/google/fonts/main/ofl/zain/OFL.txt")
]


def _download_url(url):
    if PY3:
        return url.encode("ascii")
    return url


def _desktop_size():
    size = getDesktop(0).size()
    return size.width(), size.height()


def _responsive_skin():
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
    button_h = int(64 * scale * (ref_h / 1080.0))
    button_y = height - button_h - int(18 * scale * (ref_h / 1080.0))
    button_w = int((width - button_margin * 2 - button_gap) / 2)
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
    button_font = max(26, int(36 * scale * (ref_h / 1080.0)))
    skin = '''<screen name="ArabicFontsOnline" position="0,0" size="%d,%d" title="خطوط عربية من الإنترنت" backgroundColor="#16000000" flags="wfNoBorder">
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
<widget name="Preview" position="%d,%d" size="%d,%d" font="ArabicSaviorPreview;%d" foregroundColor="#FFFFFF" backgroundColor="#16000000" transparent="1" halign="center" valign="center" zPosition="2" />
<widget source="key_red" position="%d,%d" size="%d,%d" render="Label" font="Regular;%d" foregroundColor="#FFFFFF" backgroundColor="#991B1B" transparent="0" halign="center" valign="center" zPosition="3" />
<widget source="key_green" position="%d,%d" size="%d,%d" render="Label" font="Regular;%d" foregroundColor="#FFFFFF" backgroundColor="#15803D" transparent="0" halign="center" valign="center" zPosition="3" />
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
        button_margin + button_w + button_gap, button_y, button_w, button_h, button_font
    )

    if DreamOS():
        import re
        def clean_list_widget(match):
            return re.sub(r' (?:font|secondfont|selectionColor)="[^"]*"', '', match.group(0))
        skin = re.sub(r'<widget name="(?:config|list)"[^>]*>', clean_list_widget, skin)
    return skin


class ArabicFontsOnline(ConfigListScreen, Screen):
    def __init__(self, session):
        Screen.__init__(self, session)
        self.skin = _responsive_skin()
        choices = [(item[0], item[1]) for item in FONT_CATALOG]
        self.font_choice = ConfigSelection(default=choices[0][0], choices=choices)
        ConfigListScreen.__init__(self, [getConfigListEntry(_("اختيار الخط العربي"), self.font_choice)])
        self["brand"] = Label(_("منقذ اللغة العربية"))
        self["version"] = Label(_("Version %s") % VER)
        self["clock"] = Label("")
        self["date"] = Label("")
        self["paneltitle"] = Label(_("خطوط عربية من الإنترنت"))
        self["config"].list = [getConfigListEntry(_("اختيار الخط العربي"), self.font_choice)]
        self["config"].onSelectionChanged.append(self.previewSelected)
        self["Preview"] = Label(PREVIEW_TEXT)
        self["key_red"] = StaticText(_("رجوع"))
        self["key_green"] = StaticText(_("تحميل الخط"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
            "cancel": self.cancel,
            "red": self.cancel,
            "green": self.downloadSelected,
            "ok": self.downloadSelected,
            "left": self.keyLeft,
            "right": self.keyRight
        }, -1)
        self.preview_path = None
        self.preview_token = 0
        self.download_requested = False
        self.requested_slug = None
        self.preview_pending = False
        self.preview_pending_slug = None
        self.clock_timer = eTimer()
        try:
            self.clock_timer.callback.append(self.updateClock)
        except Exception:
            try:
                self.clock_timer.timeout.connect(self.updateClock)
            except Exception:
                pass
        self.onLayoutFinish.append(self.startClock)
        self.onLayoutFinish.append(self.previewSelected)
        self.onClose.append(self.stopClock)
        self.onClose.append(self.removePreviewFont)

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

    def selectedFont(self):
        selected = self.font_choice.value
        for item in FONT_CATALOG:
            if item[0] == selected:
                return item
        return FONT_CATALOG[0]

    def keyLeft(self):
        ConfigListScreen.keyLeft(self)
        self.previewSelected()

    def keyRight(self):
        ConfigListScreen.keyRight(self)
        self.previewSelected()

    def _setPreviewFont(self, filename):
        try:
            addFont(filename, PREVIEW_ALIAS, 100, 1)
            width, height = _desktop_size()
            ref_w = 2560.0 if max(width, height) > 1920 else 1920.0
            ref_h = 1440.0 if max(width, height) > 1920 else 1080.0
            scale = max(0.55, min(float(width) / ref_w, float(height) / ref_h))
            font_size = max(54, int(104 * scale * (ref_h / 1080.0)))
            if self["Preview"].instance:
                self["Preview"].instance.setFont(gFont(PREVIEW_ALIAS, font_size))
                self["Preview"].setText(PREVIEW_TEXT)
            self.preview_path = filename
        except Exception:
            pass

    def previewSelected(self):
        item = self.selectedFont()
        if self.preview_pending_slug != item[0]:
            self.preview_pending = False
            self.preview_pending_slug = None
        if self.requested_slug and self.requested_slug != item[0]:
            self.download_requested = False
            self.requested_slug = None
        self.preview_token += 1
        token = self.preview_token
        preview_file = "/tmp/ArabicSavior-%s-preview.ttf" % item[0]
        if os.path.isfile(preview_file) and isArabicFont(preview_file):
            self._setPreviewFont(preview_file)
            return
        try:
            self.preview_pending = True
            self.preview_pending_slug = item[0]
            deferred = getPage(_download_url(item[3]), timeout=25)
            deferred.addCallback(self.previewDownloaded, item, preview_file, token)
            deferred.addErrback(self.downloadError, token)
        except Exception:
            self.preview_pending = False
            self.preview_pending_slug = None

    def previewDownloaded(self, data, item, preview_file, token):
        if token != self.preview_token:
            return data
        self.preview_pending = False
        self.preview_pending_slug = None
        try:
            handle = open(preview_file, "wb")
            try:
                handle.write(data)
            finally:
                handle.close()
            if not isArabicFont(preview_file):
                raise ValueError("Downloaded file does not contain Arabic glyphs")
            self._setPreviewFont(preview_file)
            if self.download_requested and self.requested_slug == item[0]:
                self.download_requested = False
                self.requested_slug = None
                self.downloadLicense(item, preview_file)
        except Exception:
            pass
        return data

    def downloadError(self, error, token=None):
        if token is None or token == self.preview_token:
            self.preview_pending = False
            self.preview_pending_slug = None
            self.download_requested = False
            self.requested_slug = None
        return None

    def downloadSelected(self):
        item = self.selectedFont()
        preview_file = "/tmp/ArabicSavior-%s-preview.ttf" % item[0]
        self.download_requested = True
        self.requested_slug = item[0]
        if os.path.isfile(preview_file) and isArabicFont(preview_file):
            self.download_requested = False
            self.requested_slug = None
            self.downloadLicense(item, preview_file)
        elif not (self.preview_pending and self.preview_pending_slug == item[0]):
            self.previewSelected()

    def downloadLicense(self, item, preview_file):
        try:
            deferred = getPage(_download_url(item[4]), timeout=25)
            deferred.addCallback(self.saveDownloadedFont, item, preview_file)
            deferred.addErrback(self.downloadError)
        except Exception:
            pass

    def saveDownloadedFont(self, license_data, item, preview_file):
        try:
            if not isArabicFont(preview_file):
                raise ValueError("Arabic font validation failed")
            if not os.path.isdir(FONTSDIR):
                os.makedirs(FONTSDIR)
            destination = os.path.join(FONTSDIR, item[2])
            license_path = os.path.join(FONTSDIR, item[0] + "-OFL.txt")
            shutil.copyfile(preview_file, destination)
            handle = open(license_path, "wb")
            try:
                handle.write(license_data)
            finally:
                handle.close()
            self.close(destination)
        except Exception:
            pass
        return license_data


    def removePreviewFont(self):
        # Keep the temporary font file cached; it avoids downloading the same preview again.
        return

    def cancel(self):
        self.close(None)
