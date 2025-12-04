import tkinter as tk
from tkinter import messagebox, simpledialog
import datetime

def dstr(d): return d.strftime("%Y-%m-%d")  #mengubah tanggal menjadi teks
def pdate(s): return datetime.datetime.strptime(s, "%Y-%m-%d").date()  #mengubah teks menjadi tanggal asli

class PeriodData:
    def __init__(self):
        self.last_period = None
        self.cycle_length = 28
        self.period_length = 5
        self.luteal_length = 14

    def set_data(self, hpht, cycle, period, luteal=14):
        self.last_period = hpht
        self.cycle_length = cycle
        self.period_length = period
        self.luteal_length = luteal

    def next_period_from(self, hpht):
        return hpht + datetime.timedelta(days=self.cycle_length)

    def ovulation_from(self, hpht):
        return self.next_period_from(hpht) - datetime.timedelta(days=self.luteal_length)

    def fertile_window_from(self, hpht):
        ov = self.ovulation_from(hpht)
        return (ov - datetime.timedelta(days=3), ov + datetime.timedelta(days=1))

    def status_for_date(self, date):
        if not self.last_period:
            return ("No Data", {})

        hpht = self.last_period
        cycle = self.cycle_length

        while hpht + datetime.timedelta(days=cycle) <= date:
            hpht += datetime.timedelta(days=cycle)
        while hpht > date:
            hpht -= datetime.timedelta(days=cycle)

        pe = hpht + datetime.timedelta(days=self.period_length - 1)
        np = self.next_period_from(hpht)
        ov = self.ovulation_from(hpht)
        fw0, fw1 = self.fertile_window_from(hpht)
        pms0 = np - datetime.timedelta(days=5)
        pms1 = np - datetime.timedelta(days=1)

        if hpht <= date <= pe:
            return (f"Menstruasi (hari ke-{(date - hpht).days + 1})", {"hpht": hpht})

        if fw0 <= date <= fw1:
            return ("Masa Subur", {"fw": (fw0, fw1), "ov": ov})

        if date == ov:
            return ("Ovulasi", {"ov": ov})

        if pms0 <= date <= pms1:
            return ("PMS", {"pms": (pms0, pms1)})

        return ("Normal", {})


class MoonSync:
    def __init__(self, root):
        self.root = root
        self.root.title("MoonSync")
        self.root.geometry("420x480")
        self.model = PeriodData()

        self.today = datetime.date.today()
        self.cy = self.today.year
        self.cm = self.today.month

        self.header()
        self.make_calendar()

    def header(self):
        frame = tk.Frame(self.root)
        frame.pack(pady=8)

        tk.Button(frame, text="Input HPHT", command=self.input_hpht).pack(side="left", padx=5)
        tk.Button(frame, text="<", command=self.prev_month).pack(side="left", padx=5)
        tk.Button(frame, text=">", command=self.next_month).pack(side="left", padx=5)

        self.title_label = tk.Label(self.root, text="", font=("Arial", 14, "bold"))
        self.title_label.pack()

    def make_calendar(self):
        if hasattr(self, "cal_frame"):
            self.cal_frame.destroy()

        self.cal_frame = tk.Frame(self.root)
        self.cal_frame.pack()

        self.title_label.config(
            text=datetime.date(self.cy, self.cm, 1).strftime("%B %Y")
        )

        days = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
        head = tk.Frame(self.cal_frame)
        head.pack()

        for wd in days:
            tk.Label(head, text=wd, width=5).pack(side="left")

        grid = tk.Frame(self.cal_frame)
        grid.pack()

        first = datetime.date(self.cy, self.cm, 1)
        start = first.weekday()
        col = start
        row = 1

        nextf = datetime.date(self.cy, 12, 31) if self.cm == 12 else datetime.date(self.cy, self.cm + 1, 1)
        lastday = (nextf - datetime.timedelta(days=1)).day

        for day in range(1, lastday + 1):
            date = datetime.date(self.cy, self.cm, day)
            status, _ = self.model.status_for_date(date)

            bg = "white"
            if "Menstruasi" in status:
                bg = "#FF8BA0"
            elif "Subur" in status:
                bg = "#FFE29A"
            elif "Ovulasi" in status:
                bg = "#FFB7D5"
            elif "PMS" in status:
                bg = "#CEB7FF"

            btn = tk.Button(
                grid, text=str(day), width=5, bg=bg,
                command=lambda dd=date: self.show_info(dd)
            )
            btn.grid(row=row, column=col, padx=2, pady=2)

            if date == datetime.date.today():
                btn.config(relief="solid", bd=2)

            col += 1
            if col > 6:
                col = 0
                row += 1

    def show_info(self, date):
        status, meta = self.model.status_for_date(date)

        msg = f"Tanggal: {date}\nStatus: {status}\n"
        if "hpht" in meta:
            msg += f"HPHT siklus ini: {meta['hpht']}\n"
        if "ov" in meta:
            msg += f"Ovulasi: {meta['ov']}\n"
        if "fw" in meta:
            msg += f"Masa Subur: {meta['fw'][0]} - {meta['fw'][1]}\n"
        if "pms" in meta:
            msg += f"PMS: {meta['pms'][0]} - {meta['pms'][1]}\n"

        messagebox.showinfo("Info Hari", msg)

    def input_hpht(self):
        try:
            y = int(simpledialog.askstring("HPHT", "Tahun (YYYY):"))
            m = int(simpledialog.askstring("HPHT", "Bulan (1-12):"))
            d = int(simpledialog.askstring("HPHT", "Tanggal (1-31):"))
            cycle = int(simpledialog.askstring("HPHT", "Panjang siklus:"))
            period = int(simpledialog.askstring("HPHT", "Lama haid (hari):"))
        except:
            messagebox.showerror("Error", "Input tidak valid.")
            return

        hpht = datetime.date(y, m, d)
        self.model.set_data(hpht, cycle, period)

        # ==============================
        #  FITUR BARU: PERINGATAN HAID > 14 HARI
        # ==============================
        if period > 14:
            warning_text = (
                f"Lama haid yang Anda masukkan: {period} hari.\n\n"
                "⚠ *Ini melebihi batas normal.*\n"
                "Normalnya haid berlangsung 3–7 hari, dan kondisi > 14 hari "
                "disebut sebagai *menorrhagia* (perdarahan berlebih).\n\n"
                "Saran:\n"
                "• Pantau jumlah darah dan durasinya.\n"
                "• Perbanyak istirahat & minum air.\n"
                "• Bila perdarahan banyak atau disertai pusing/lemas,\n"
                "  segera periksa ke dokter untuk evaluasi lebih lanjut.\n"
            )
            messagebox.showwarning("PERINGATAN: Haid Tidak Normal", warning_text)

        self.make_calendar()
        messagebox.showinfo("OK", "Data HPHT disimpan.")

    def prev_month(self):
        if self.cm == 1:
            self.cm = 12
            self.cy -= 1
        else:
            self.cm -= 1
        self.make_calendar()

    def next_month(self):
        if self.cm == 12:
            self.cm = 1
            self.cy += 1
        else:
            self.cm += 1
        self.make_calendar()


if __name__ == "__main__":
    root = tk.Tk()
    app = MoonSync(root)
    root.mainloop()
