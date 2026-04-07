const I18N = {
    sv: {
        lang_name: "Svenska",
        flag: "🇸🇪",
        dashboard: {
            title: "Varma Pizza Hub",
            subtitle: "Välj vad du vill göra:",
            kitchen_mode_on: "Slå på kökläge",
            kitchen_mode_off: "Stäng kökläge",
            egenkontroll_title: "Egenkontroll (HACCP)",
            egenkontroll_desc: "Köket fyller i per pass och signerar. Ledning ser rapport och kan ändra pass.",
            kitchen_ipad: "Kök (iPad)",
            ledning_rapport: "Ledning → Rapport",
            change_passes: "Ändra passlista",
            show_recipes: "Visa recept",
            create_label: "Skapa etikett",
            inventory_forecast: "Lagerprognos",
            cost_calculator: "Kostnadskalkylator",
            show_statistics: "Visa statistik",
            admin_panel: "Adminpanel",
            report_waste: "Rapportera svinn (pizza)",
            waste_report: "Svinnrapport",
            inventory_startup: "Inventering (uppstart)"
        },
        kitchen: {
            title: "Kök / iPad",
            egenkontroll: "Egenkontroll",
            production: "Produktion",
            waste: "Svinn",
            back_dashboard: "Tillbaka till Dashboard",
            register_production: "Registrera produktion",
            report_waste: "Rapportera svinn",
            pass_label: "Pass",
            signature: "Signatur",
            save: "Spara",
            morning: "Morgon",
            forenoon: "Förmiddag",
            afternoon: "Eftermiddag",
            evening: "Kväll",
            staff_register: "Personalliggare",
            clock_in_out: "Stämpla IN/UT"
        },
        production: {
            title: "Registrera produktion → Lager",
            pizza: "Pizza",
            quantity: "Antal",
            signature: "Signatur (ditt namn)",
            signature_placeholder: "Skriv ditt namn",
            comment: "Kommentar (valfri)",
            comment_placeholder: "t.ex. extra batch",
            add_to_inventory: "Lägg till i lager",
            register_more: "Registrera fler",
            back_kitchen: "Tillbaka till Kök/iPad",
            success_added: "Lagt till",
            pcs: "st",
            in_inventory: "i lager. Signerat av",
            select_pizza: "Välj en pizza",
            min_one: "Antal måste vara minst 1",
            signature_required: "Signatur är obligatorisk"
        },
        waste: {
            title: "Rapportera svinn",
            pizza: "Pizza",
            quantity: "Antal",
            reason: "Orsak",
            comment: "Kommentar (valfri)",
            comment_placeholder: "t.ex. bränd, tappad",
            signature: "Signatur",
            signature_placeholder: "Ditt namn",
            report_waste: "Rapportera svinn",
            back_kitchen: "Tillbaka till Kök/iPad",
            reason_burned: "Bränd",
            reason_damaged: "Skada / Trasig",
            reason_wrong_topping: "Fel topping",
            reason_quality: "Kvalitet",
            reason_too_old: "För gammal",
            reason_other: "Annat",
            success: "Svinn registrerat",
            pcs: "st",
            deducted: "har dragits från lager",
            select_pizza: "Välj pizza",
            min_one: "Minst 1 st",
            signature_required: "Signatur krävs"
        },
        egenkontroll: {
            title: "Egenkontroll (HACCP)",
            date: "Datum",
            pass_label: "Pass",
            temperature: "Temperatur",
            cleaning: "Städning",
            hygiene: "Hygien",
            notes: "Anteckningar",
            signature: "Signatur",
            save: "Spara",
            ok: "OK",
            not_ok: "Ej OK",
            saved: "Sparad",
            not_saved: "Ej sparad"
        },
        common: {
            back: "Tillbaka",
            save: "Spara",
            cancel: "Avbryt",
            confirm: "Bekräfta",
            yes: "Ja",
            no: "Nej",
            pcs: "st",
            kg: "kg",
            g: "g"
        },
        staff: {
            title: "Personalliggare",
            instructions: "Stämpla IN när du börjar och UT när du slutar. Personnummer + signering krävs.",
            name: "Namn (rekommenderat)",
            pnr: "Personnummer *",
            signature: "Signering *",
            comment: "Kommentar (valfritt)",
            clock_in: "STÄMPLA IN",
            clock_out: "STÄMPLA UT",
            today_stamps: "Dagens stämplingar",
            back_kitchen: "Tillbaka till Kök/iPad",
            management_report: "Ledning: rapport"
        }
    },
    en: {
        lang_name: "English",
        flag: "🇬🇧",
        dashboard: {
            title: "Varma Pizza Hub",
            subtitle: "Choose what you want to do:",
            kitchen_mode_on: "Turn on kitchen mode",
            kitchen_mode_off: "Turn off kitchen mode",
            egenkontroll_title: "Self-Control (HACCP)",
            egenkontroll_desc: "Kitchen fills in per shift and signs. Management sees report and can change shifts.",
            kitchen_ipad: "Kitchen (iPad)",
            ledning_rapport: "Management → Report",
            change_passes: "Change shift list",
            show_recipes: "Show recipes",
            create_label: "Create label",
            inventory_forecast: "Inventory forecast",
            cost_calculator: "Cost calculator",
            show_statistics: "Show statistics",
            admin_panel: "Admin panel",
            report_waste: "Report waste (pizza)",
            waste_report: "Waste report",
            inventory_startup: "Inventory (startup)"
        },
        kitchen: {
            title: "Kitchen / iPad",
            egenkontroll: "Self-Control",
            production: "Production",
            waste: "Waste",
            back_dashboard: "Back to Dashboard",
            register_production: "Register production",
            report_waste: "Report waste",
            pass_label: "Shift",
            signature: "Signature",
            save: "Save",
            morning: "Morning",
            forenoon: "Forenoon",
            afternoon: "Afternoon",
            evening: "Evening",
            staff_register: "Staff Register",
            clock_in_out: "Clock IN/OUT"
        },
        production: {
            title: "Register production → Inventory",
            pizza: "Pizza",
            quantity: "Quantity",
            signature: "Signature (your name)",
            signature_placeholder: "Write your name",
            comment: "Comment (optional)",
            comment_placeholder: "e.g. extra batch",
            add_to_inventory: "Add to inventory",
            register_more: "Register more",
            back_kitchen: "Back to Kitchen/iPad",
            success_added: "Added",
            pcs: "pcs",
            in_inventory: "to inventory. Signed by",
            select_pizza: "Select a pizza",
            min_one: "Quantity must be at least 1",
            signature_required: "Signature is required"
        },
        waste: {
            title: "Report waste",
            pizza: "Pizza",
            quantity: "Quantity",
            reason: "Reason",
            comment: "Comment (optional)",
            comment_placeholder: "e.g. burned, dropped",
            signature: "Signature",
            signature_placeholder: "Your name",
            report_waste: "Report waste",
            back_kitchen: "Back to Kitchen/iPad",
            reason_burned: "Burned",
            reason_damaged: "Damaged / Broken",
            reason_wrong_topping: "Wrong topping",
            reason_quality: "Quality",
            reason_too_old: "Too old",
            reason_other: "Other",
            success: "Waste registered",
            pcs: "pcs",
            deducted: "has been deducted from inventory",
            select_pizza: "Select pizza",
            min_one: "At least 1 pc",
            signature_required: "Signature required"
        },
        egenkontroll: {
            title: "Self-Control (HACCP)",
            date: "Date",
            pass_label: "Shift",
            temperature: "Temperature",
            cleaning: "Cleaning",
            hygiene: "Hygiene",
            notes: "Notes",
            signature: "Signature",
            save: "Save",
            ok: "OK",
            not_ok: "Not OK",
            saved: "Saved",
            not_saved: "Not saved"
        },
        common: {
            back: "Back",
            save: "Save",
            cancel: "Cancel",
            confirm: "Confirm",
            yes: "Yes",
            no: "No",
            pcs: "pcs",
            kg: "kg",
            g: "g"
        },
        staff: {
            title: "Staff Register",
            instructions: "Clock IN when you start and OUT when you finish. Personal ID + signature required.",
            name: "Name (recommended)",
            pnr: "Personal ID *",
            signature: "Signature *",
            comment: "Comment (optional)",
            clock_in: "CLOCK IN",
            clock_out: "CLOCK OUT",
            today_stamps: "Today's entries",
            back_kitchen: "Back to Kitchen/iPad",
            management_report: "Management: report"
        }
    },
    th: {
        lang_name: "ไทย",
        flag: "🇹🇭",
        dashboard: {
            title: "Varma Pizza Hub",
            subtitle: "เลือกสิ่งที่ต้องการทำ:",
            kitchen_mode_on: "เปิดโหมดครัว",
            kitchen_mode_off: "ปิดโหมดครัว",
            egenkontroll_title: "ตรวจสอบตัวเอง (HACCP)",
            egenkontroll_desc: "ครัวกรอกข้อมูลแต่ละกะและเซ็นชื่อ ผู้จัดการดูรายงานและเปลี่ยนกะได้",
            kitchen_ipad: "ครัว (iPad)",
            ledning_rapport: "ผู้จัดการ → รายงาน",
            change_passes: "เปลี่ยนรายการกะ",
            show_recipes: "ดูสูตร",
            create_label: "สร้างฉลาก",
            inventory_forecast: "พยากรณ์สต็อก",
            cost_calculator: "คำนวณต้นทุน",
            show_statistics: "ดูสถิติ",
            admin_panel: "แอดมิน",
            report_waste: "รายงานของเสีย (พิซซ่า)",
            waste_report: "รายงานของเสีย",
            inventory_startup: "สต็อก (เริ่มต้น)"
        },
        kitchen: {
            title: "ครัว / iPad",
            egenkontroll: "ตรวจสอบตัวเอง",
            production: "การผลิต",
            waste: "ของเสีย",
            back_dashboard: "กลับหน้าหลัก",
            register_production: "ลงทะเบียนการผลิต",
            report_waste: "รายงานของเสีย",
            pass_label: "กะ",
            signature: "ลายเซ็น",
            save: "บันทึก",
            morning: "เช้า",
            forenoon: "สาย",
            afternoon: "บ่าย",
            evening: "เย็น",
            staff_register: "ทะเบียนพนักงาน",
            clock_in_out: "ลงเวลาเข้า/ออก"
        },
        production: {
            title: "ลงทะเบียนการผลิต → สต็อก",
            pizza: "พิซซ่า",
            quantity: "จำนวน",
            signature: "ลายเซ็น (ชื่อคุณ)",
            signature_placeholder: "เขียนชื่อของคุณ",
            comment: "หมายเหตุ (ไม่บังคับ)",
            comment_placeholder: "เช่น แบทช์พิเศษ",
            add_to_inventory: "เพิ่มเข้าสต็อก",
            register_more: "ลงทะเบียนเพิ่ม",
            back_kitchen: "กลับไปครัว/iPad",
            success_added: "เพิ่มแล้ว",
            pcs: "ชิ้น",
            in_inventory: "เข้าสต็อก เซ็นโดย",
            select_pizza: "เลือกพิซซ่า",
            min_one: "จำนวนต้องอย่างน้อย 1",
            signature_required: "ต้องมีลายเซ็น"
        },
        waste: {
            title: "รายงานของเสีย",
            pizza: "พิซซ่า",
            quantity: "จำนวน",
            reason: "เหตุผล",
            comment: "หมายเหตุ (ไม่บังคับ)",
            comment_placeholder: "เช่น ไหม้ ตก",
            signature: "ลายเซ็น",
            signature_placeholder: "ชื่อของคุณ",
            report_waste: "รายงานของเสีย",
            back_kitchen: "กลับไปครัว/iPad",
            reason_burned: "ไหม้",
            reason_damaged: "เสียหาย / แตก",
            reason_wrong_topping: "ท็อปปิ้งผิด",
            reason_quality: "คุณภาพ",
            reason_too_old: "เก่าเกินไป",
            reason_other: "อื่นๆ",
            success: "บันทึกของเสียแล้ว",
            pcs: "ชิ้น",
            deducted: "ถูกหักจากสต็อกแล้ว",
            select_pizza: "เลือกพิซซ่า",
            min_one: "อย่างน้อย 1 ชิ้น",
            signature_required: "ต้องมีลายเซ็น"
        },
        egenkontroll: {
            title: "ตรวจสอบตัวเอง (HACCP)",
            date: "วันที่",
            pass_label: "กะ",
            temperature: "อุณหภูมิ",
            cleaning: "ความสะอาด",
            hygiene: "สุขอนามัย",
            notes: "หมายเหตุ",
            signature: "ลายเซ็น",
            save: "บันทึก",
            ok: "ผ่าน",
            not_ok: "ไม่ผ่าน",
            saved: "บันทึกแล้ว",
            not_saved: "ยังไม่บันทึก"
        },
        common: {
            back: "กลับ",
            save: "บันทึก",
            cancel: "ยกเลิก",
            confirm: "ยืนยัน",
            yes: "ใช่",
            no: "ไม่",
            pcs: "ชิ้น",
            kg: "กก.",
            g: "ก."
        },
        staff: {
            title: "ทะเบียนพนักงาน",
            instructions: "ลงเวลาเข้าเมื่อเริ่มงาน และลงเวลาออกเมื่อเลิกงาน ต้องมีเลขประจำตัวและลายเซ็น",
            name: "ชื่อ (แนะนำ)",
            pnr: "เลขประจำตัว *",
            signature: "ลายเซ็น *",
            comment: "หมายเหตุ (ไม่บังคับ)",
            clock_in: "ลงเวลาเข้า",
            clock_out: "ลงเวลาออก",
            today_stamps: "รายการวันนี้",
            back_kitchen: "กลับไปครัว/iPad",
            management_report: "ผู้จัดการ: รายงาน"
        }
    }
};

let currentLang = localStorage.getItem('pizzahub_lang') || 'sv';

function setLang(lang) {
    currentLang = lang;
    localStorage.setItem('pizzahub_lang', lang);
    applyTranslations();
    updateLangSwitcher();
}

function t(key) {
    const keys = key.split('.');
    let value = I18N[currentLang];
    for (const k of keys) {
        if (value && value[k] !== undefined) {
            value = value[k];
        } else {
            let fallback = I18N['sv'];
            for (const fk of keys) {
                if (fallback && fallback[fk] !== undefined) {
                    fallback = fallback[fk];
                } else {
                    return key;
                }
            }
            return fallback;
        }
    }
    return value;
}

function applyTranslations() {
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        const translation = t(key);
        if (el.tagName === 'INPUT' && el.type !== 'submit') {
            if (el.placeholder) el.placeholder = translation;
        } else if (el.tagName === 'OPTION') {
            el.textContent = translation;
        } else {
            el.textContent = translation;
        }
    });
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.getAttribute('data-i18n-placeholder');
        el.placeholder = t(key);
    });
    document.querySelectorAll('[data-i18n-title]').forEach(el => {
        const key = el.getAttribute('data-i18n-title');
        el.title = t(key);
    });
}

function updateLangSwitcher() {
    document.querySelectorAll('.lang-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.getAttribute('data-lang') === currentLang) {
            btn.classList.add('active');
        }
    });
}

function createLangSwitcher() {
    const switcher = document.createElement('div');
    switcher.className = 'lang-switcher';
    switcher.innerHTML = `
        <button class="lang-btn ${currentLang === 'sv' ? 'active' : ''}" data-lang="sv" onclick="setLang('sv')">🇸🇪</button>
        <button class="lang-btn ${currentLang === 'en' ? 'active' : ''}" data-lang="en" onclick="setLang('en')">🇬🇧</button>
        <button class="lang-btn ${currentLang === 'th' ? 'active' : ''}" data-lang="th" onclick="setLang('th')">🇹🇭</button>
    `;
    return switcher;
}

document.addEventListener('DOMContentLoaded', () => {
    currentLang = localStorage.getItem('pizzahub_lang') || 'sv';
    const header = document.querySelector('header') || document.querySelector('.header-row') || document.body.firstElementChild;
    if (header && !document.querySelector('.lang-switcher')) {
        const switcher = createLangSwitcher();
        if (header.tagName === 'HEADER') {
            header.appendChild(switcher);
        } else {
            header.insertBefore(switcher, header.firstChild);
        }
    }
    applyTranslations();
});
