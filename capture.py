#!/usr/bin/env python3
"""Capture NezamMonitor Pro Android tutorial screenshots on a CI emulator.
Fake demo data only. Sensitive actions are shown, never confirmed."""
import subprocess, time, re, os, json, sys

SHOTS = os.environ.get("SHOTS_DIR", "shots")
os.makedirs(SHOTS, exist_ok=True)
LOG = []

def adb(*args, timeout=120):
    r = subprocess.run(["adb"] + list(args), capture_output=True, text=True, timeout=timeout)
    return r.stdout + r.stderr

def dump():
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    return adb("exec-out", "cat", "/sdcard/ui.xml")

def nodes(xml=None):
    xml = xml or dump()
    res = []
    for m in re.finditer(r'<node[^>]*text="([^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml):
        res.append((m.group(1), *map(int, m.groups()[1:])))
    for m in re.finditer(r'<node[^>]*content-desc="([^"]+)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml):
        res.append(("@" + m.group(1), *map(int, m.groups()[1:])))
    return res

def texts():
    return [n[0] for n in nodes() if n[0]]

def find(text, nth=0):
    hits = [n for n in nodes() if text in n[0]]
    print("find", repr(text), hits[:4], flush=True)
    if len(hits) <= nth:
        return None
    t, x1, y1, x2, y2 = hits[nth]
    return ((x1 + x2) // 2, (y1 + y2) // 2)

def tap_xy(x, y, wait=2.5):
    print("tap", x, y, flush=True)
    adb("shell", "input", "tap", str(x), str(y)); time.sleep(wait)

def tap_text(text, nth=0, wait=2.5):
    c = find(text, nth)
    if not c:
        print("NOT FOUND", text, flush=True); return False
    tap_xy(c[0], c[1], wait); return True

def long_press_text(text, nth=0, wait=2.5):
    c = find(text, nth)
    if not c:
        print("NOT FOUND LP", text, flush=True); return False
    adb("shell", "input", "swipe", str(c[0]), str(c[1]), str(c[0]), str(c[1]), "900")
    time.sleep(wait); return True

def swipe_up(wait=1.8):
    adb("shell", "input", "swipe", "450", "1250", "450", "500", "350"); time.sleep(wait)

def swipe_down(wait=1.8):
    adb("shell", "input", "swipe", "450", "500", "450", "1250", "350"); time.sleep(wait)

def back(wait=2):
    adb("shell", "input", "keyevent", "4"); time.sleep(wait)

def key(code, wait=1.2):
    adb("shell", "input", "keyevent", str(code)); time.sleep(wait)

def type_text(s, wait=1.5):
    adb("shell", "input", "text", s); time.sleep(wait)

def shot(name):
    p = os.path.join(SHOTS, name)
    with open(p, "wb") as f:
        subprocess.run(["adb", "exec-out", "screencap", "-p"], stdout=f, timeout=60)
    t = texts()
    LOG.append({"shot": name, "size": os.path.getsize(p), "texts": t[:40]})
    print("shot", name, os.path.getsize(p), t[:12], flush=True)

def wait_for(text, tries=20):
    for i in range(tries):
        t = texts()
        if any("isn't responding" in x for x in t):
            tap_text("Wait", wait=3); continue
        if any(text in x for x in t):
            return True
        time.sleep(2)
    print("WAIT_FAIL", text, flush=True); return False

def launch():
    adb("shell", "am", "start", "-n", "com.nezammonitor.app/.LauncherDefault")
    time.sleep(6)

def drawer(item):
    if not tap_text("@منو", wait=2):
        tap_xy(820, 110, 2)
    time.sleep(1)
    if tap_text(item, wait=3.5):
        return True
    for _ in range(3):
        adb("shell","input","swipe","700","1200","700","600","350"); time.sleep(1.2)
        if tap_text(item, wait=3.5):
            return True
    return False


def ensure_app():
    t=texts()
    if any("خروج از برنامه" in x for x in t):
        tap_text("خیر", wait=2); t=texts()
    if not any(any(k in x for k in ("خانه","پرونده","حق‌الزحمه","تنظیمات","ورود اطلاعات","بروزرسانی")) for x in t):
        print("APP_NOT_FOREGROUND relaunch", t[:6], flush=True)
        launch(); wait_for("ورود اطلاعات", tries=10)

def goto(item, expect=None):
    ensure_app()
    drawer(item)
    if expect:
        wait_for(expect, tries=10)

def main():
    # --- first run / permission / empty home ---
    launch()
    if wait_for("All files access", tries=8):
        shot("g01-first-run-permission.png")
        tap_xy(810, 505, 2.5)
        shot("g02-all-files-on.png")
        back(3)
    wait_for("ورود اطلاعات")
    shot("g03-home-empty.png")
    swipe_up(); shot("g04-home-empty-scroll.png"); swipe_down()

    # --- drawer + update (fake, never submitted) ---
    if not tap_text("@منو", wait=2):
        tap_xy(820, 110, 2)
    shot("g05-drawer.png")
    tap_text("بروزرسانی", wait=3.5)
    shot("g06-update.png")
    if tap_text("شماره عضویت", wait=2):
        type_text("000000", wait=1.5)
    shot("g07-update-user.png")
    swipe_down()
    if tap_text("رمز عبور", wait=2):
        type_text("123456", wait=1.5)
    shot("g08-update-filled.png")
    back(2)  # hide keyboard
    swipe_up(); shot("g09-update-scroll.png"); swipe_down()
    back(3)

    # --- cases empty state ---
    goto("پرونده‌ها", "هنوز پرونده‌ای نیست")
    shot("g10-cases-empty.png")
    goto("خانه", "ورود اطلاعات")

    # --- import fake data via picker ---
    wait_for("ورود اطلاعات")
    tap_text("ورود اطلاعات", wait=3.5)
    wait_for("Recent", tries=10)
    shot("g11-file-picker.png")
    if not tap_text("@Search", wait=2.5):
        tap_xy(746, 113, 2.5)
    type_text("nezammonitor", wait=3)
    shot("g12-picker-search.png")
    back(2)  # hide keyboard
    for _ in range(6):
        key(20, 0.8)  # DPAD_DOWN
    shot("g13-picker-file-focused.png")
    key(66, 5)  # ENTER = select
    wait_for("وارد شد", tries=15)
    shot("g14-home-imported.png")
    swipe_up(); shot("g15-home-imported-scroll.png"); swipe_down()
    tap_text("بستن پیام", wait=2)

    # --- exit dialog ---
    back(2.5); shot("g16-exit-dialog.png"); tap_text("خیر", wait=2)

    # --- cases ---
    goto("پرونده‌ها", "900001")
    shot("g17-cases-list.png")
    swipe_up(); shot("g18-cases-scroll.png"); swipe_down()
    if tap_text("جستجوی شماره پرونده", wait=2):
        type_text("900001", wait=2.5); shot("g19-cases-search.png")
        back(2); back(2.5); goto("پرونده‌ها", "900001")
    if tap_text("فیلتر پیشرفته", wait=3):
        shot("g20-cases-filter.png")
        tap_text("گروه ب", wait=1.5); tap_text("اعمال فیلتر", wait=3)
        shot("g21-cases-filtered.png"); tap_text("پاک کردن", wait=2.5)
    long_press_text("900002", wait=3); shot("g22-case-longpress.png"); back(2)
    tap_text("900002", wait=3.5); shot("g23-case-detail-main.png")
    swipe_up(); shot("g24-case-detail-building.png")
    swipe_up(); shot("g25-case-detail-more.png")
    swipe_up(); shot("g26-case-detail-eng-fees.png")
    swipe_up(); shot("g27-case-detail-reports.png")
    back(2.5)

    # --- engineers + directory ---
    goto("مهندسین", "900001"); shot("g28-engineers-list.png")
    if tap_text("فیلتر پیشرفته", wait=3):
        shot("g29-engineers-filter.png"); back(2)
    tap_text("900001", wait=3.5); shot("g30-engineer-detail.png")
    swipe_up(); shot("g31-engineer-detail-scroll.png"); swipe_down()
    tap_text("مهندس نمونه", wait=3.5); shot("g32-directory-not-found.png")
    back(2.5); back(2.5)

    # --- fees + receipts ---
    goto("حق‌الزحمه", "مالک نمونه"); shot("g33-fees-list.png")
    if tap_text("فیلتر پیشرفته", wait=3):
        shot("g34-fees-filter.png"); back(2)
    tap_text("مالک نمونه", nth=0, wait=2); tap_text("مالک نمونه", nth=1, wait=2)
    shot("g35-fees-selected.png")
    long_press_text("مالک نمونه", wait=3.5); shot("g36-fee-detail.png"); back(2.5)
    tap_text("دریافتی‌ها", wait=3); shot("g37-receipts.png")
    swipe_up(); shot("g38-receipts-scroll.png"); swipe_down()

    # --- reports ---
    goto("گزارش‌ها", "900001"); shot("g39-reports-list.png")
    if tap_text("فیلتر پیشرفته", wait=3):
        shot("g40-reports-filter.png"); back(2)
    tap_text("900001", wait=3.5); shot("g41-report-detail.png"); back(2.5)

    # --- follow-up ---
    goto("پیگیری‌ها", "900001"); shot("g42-followup-list.png")
    if tap_text("فیلتر پیشرفته", wait=3):
        shot("g43-followup-filter.png"); back(2)
    for _ in range(6):
        if find("افزودن توضیحات"):
            break
        swipe_up()
    if tap_text("افزودن توضیحات", wait=3):
        shot("g44-followup-edit.png")
        type_text("yaddasht-nemoone", wait=2)
        shot("g45-followup-typed.png")
        back(2); tap_text("ذخیره", wait=3); shot("g46-followup-saved.png")

    # --- report generator ---
    goto("تولید گزارش", "انتخاب مرحله"); shot("g47-reportgen.png")
    if tap_text("تولید گزارش PDF", wait=3):
        shot("g53-pdf-dialog.png")
        if find("لغو") or find("تأیید") or find("بستن"):
            back(2)
    if tap_text("تغییر زمان‌بندی", wait=3.5):
        shot("g65-schedule.png"); swipe_up(); shot("g66-schedule-scroll.png"); back(2.5)
    if tap_text("راهنما", wait=3.5):
        shot("g67-help.png"); swipe_up(); shot("g68-help-scroll.png"); back(2.5)
    if tap_text("مسیرها", wait=3.5):
        shot("g69-paths.png"); swipe_up(); shot("g69b-paths-scroll.png"); back(2.5)
    swipe_up(); shot("g48-reportgen-scroll.png")
    tap_text("مرحله اول", wait=2.5); shot("g49-reportgen-stage.png")
    swipe_up(); shot("g50-reportgen-cases.png")
    tap_text("مالک نمونه", wait=2); shot("g51-reportgen-selected.png")
    swipe_up(); shot("g52-reportgen-buttons.png")
    swipe_down(); swipe_down(); swipe_down()
    if tap_text("📊 تولید گزارش", wait=6):
        shot("g54-reportgen-result.png")
    swipe_up(); swipe_up()
    long_press_text("مالک نمونه", wait=3.5); shot("g55-reportgen-longpress.png")
    if tap_text("صدور مرحله‌ای", wait=3.5):
        shot("g56-wizard-stage.png")
        tap_text("مرحلهٔ اول", wait=3.5); shot("g57-wizard-step1.png")
        swipe_up(); shot("g58-wizard-step1-scroll.png"); swipe_down()
        tap_text("مرحلهٔ بعد", wait=3); shot("g59-wizard-step2.png")
        tap_text("مرحلهٔ بعد", wait=3); shot("g60-wizard-step3.png")
        tap_text("مرحلهٔ بعد", wait=3); shot("g61-wizard-step4.png")
        tap_text("مرحلهٔ بعد", wait=3); shot("g62-wizard-step5.png")
        tap_text("بستن", wait=2.5)
    tap_text("سابقهٔ گزارش‌ها", wait=3.5); shot("g63-history.png")
    swipe_up(); shot("g64-history-scroll.png"); swipe_down()

    # --- archive: add one fake case, then restore ---
    goto("بایگانی"); shot("g70-archive-empty.png")
    if tap_text("بایگانی پرونده", wait=3):
        shot("g71-archive-add.png")
        if tap_text("جستجوی شماره پرونده", wait=2):
            type_text("900011", wait=2.5); back(2)
        tap_text("900011", wait=2); shot("g72-archive-add-selected.png")
        tap_text("بایگانی (", wait=3.5); shot("g73-archive-list.png")
    tap_text("900011", wait=2)  # select for restore
    shot("g74-archive-selected.png")
    if tap_text("بیرون بردن از بایگانی", wait=3):
        shot("g75-archive-restore-dialog.png")
        tap_text("لغو", wait=2.5)  # show only here; restore below via confirm
        tap_text("بیرون بردن از بایگانی", wait=3)
        tap_text("بیرون بردن", nth=1, wait=3.5)
        shot("g76-archive-restored.png")

    # --- changes ---
    goto("تغییرات", "ایمپورت از رایانه"); shot("g77-changes.png")
    tap_text("ایمپورت از رایانه", wait=3.5); shot("g78-changes-detail.png"); back(2.5)
    swipe_up(); shot("g79-changes-scroll.png"); swipe_down()

    # --- export ---
    goto("خانه", "ورود اطلاعات"); swipe_down()
    tap_text("خروجی ویندوز", wait=3.5); shot("g80-export.png")
    swipe_up(); shot("g81-export-scroll.png")
    if tap_text("ایجاد فایل اکسل", wait=6):
        shot("g82-export-excel-done.png")
    swipe_up(); shot("g83-export-db.png")
    if tap_text("ایجاد فایل دیتابیس", wait=6):
        shot("g84-export-db-done.png")
    swipe_up(); shot("g85-export-nzmdata.png")
    swipe_down()
    if tap_text("رمز عبور", wait=2):
        type_text("1234", wait=1.5); back(2); shot("g86-export-password.png")
    if tap_text("ایجاد فایل .nzmdata", wait=6):
        shot("g87-export-nzmdata-done.png")
    swipe_up(); shot("g88-export-files.png")
    back(2.5)

    # --- settings ---
    goto("تنظیمات"); shot("g89-settings.png")
    swipe_up(); shot("g90-settings-themes.png")
    tap_text("اقیانوسی", wait=3); shot("g91-settings-ocean.png")
    tap_text("روشن لوکس", wait=3)
    swipe_up(); shot("g92-settings-ui.png")
    swipe_up(); shot("g93-settings-font.png")
    swipe_up(); shot("g94-settings-db.png")
    swipe_up(); shot("g95-settings-about.png")

    with open(os.path.join(SHOTS, "capture-log.json"), "w") as f:
        json.dump(LOG, f, ensure_ascii=False, indent=1)
    print("CAPTURE_DONE", len(LOG), flush=True)

if __name__ == "__main__":
    main()
