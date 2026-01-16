from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import time
import re

LOGIN_URL = "http://111.93.16.209/sz/login.aspx"


def fetch_latest_attendance(login_id: str, password: str) -> str:
    """
    Logs in, selects latest semester (I–VIII, no Makeup),
    extracts Course + Percentage,
    returns ONE formatted string.
    """

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 40)

    try:
        # ---------- LOGIN ----------
        driver.get(LOGIN_URL)
        wait.until(EC.presence_of_element_located((By.ID, "txtLogin")))
        driver.find_element(By.ID, "txtLogin").send_keys(login_id)
        driver.find_element(By.ID, "txtPassword").send_keys(password)
        driver.find_element(By.ID, "btnSubmit").click()

        # ---------- DASHBOARD ----------
        wait.until(EC.presence_of_element_located((By.ID, "mymenu")))
        time.sleep(1)

        # ---------- NAVIGATION ----------
        driver.find_element(By.XPATH, "//span[normalize-space()='Academics']").click()
        time.sleep(1)
        driver.find_element(By.XPATH, "//a[normalize-space()='My Attendance']").click()

        # ---------- IFRAME ----------
        wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "dataframe")))

        # ---------- SELECT LATEST SEMESTER ----------
        sem_select = Select(wait.until(
            EC.presence_of_element_located((By.ID, "ddlSem"))
        ))

        roman_map = {
            "I": 1, "II": 2, "III": 3, "IV": 4,
            "V": 5, "VI": 6, "VII": 7, "VIII": 8
        }

        best_text = None
        best_value = -1

        for opt in sem_select.options:
            text = opt.text.strip()

            if not text.startswith("Semester"):
                continue
            if "Makeup" in text:
                continue

            m = re.search(r"Semester\s*-\s*(\w+)", text)
            if not m:
                continue

            roman = m.group(1)
            if roman in roman_map and roman_map[roman] > best_value:
                best_value = roman_map[roman]
                best_text = text

        if not best_text:
            return "❌ Could not determine latest semester."

        sem_select.select_by_visible_text(best_text)

        # ---------- IFRAME RELOAD FIX ----------
        driver.switch_to.default_content()
        wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "dataframe")))
        wait.until(EC.presence_of_element_located((By.ID, "table")))

        # ---------- PARSE TABLE ----------
        soup = BeautifulSoup(driver.page_source, "html.parser")
        table = soup.find("table", id="table")

        rows = table.tbody.find_all("tr")

        lines = []
        lines.append(f"📘 *ATTENDANCE SUMMARY – {best_text}*")
        lines.append("────────────────────────────")

        for row in rows:
            cols = [c.get_text(strip=True) for c in row.find_all("td")]
            course = cols[3]
            percentage = float(cols[7])

            status = "⚠️" if percentage < 75 else "✅"
            lines.append(f"{status} {course} : {percentage:.2f}%")

        lines.append("────────────────────────────")

        return "\n".join(lines)

    except Exception as e:
        return f"❌ Error fetching attendance: {e}"

    finally:
        driver.quit()
