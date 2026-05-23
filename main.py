import tkinter as tk
from tkinter import font as tkfont, messagebox, filedialog
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
import datetime
import os

BG = "#0f172a"
CARD = "#1e293b"
ACCENT = "#38bdf8"
GREEN = "#22c55e"
FG = "#e2e8f0"


class InvoiceGenerator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PDF Invoice Generator")
        self.resizable(True, True)
        self.geometry("600x800")
        self.minsize(540, 740)
        self.resizable(True, True)
        self.items = []
        self._build()

    def _build(self):
        tk.Label(self, text="🧾  PDF Invoice Generator", bg=BG, fg=FG,
                 font=tkfont.Font(family="Helvetica", size=20, weight="bold")).pack(pady=(20,6))

        # Scrollable main frame
        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True, padx=20, pady=8)

        canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
        vsb = tk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(canvas, bg=BG)
        canvas.create_window((0,0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

        lf = tkfont.Font(family="Helvetica", size=11)
        ef = tkfont.Font(family="Helvetica", size=12)

        def section(parent, title):
            tk.Label(parent, text=title, bg=BG, fg=ACCENT,
                     font=tkfont.Font(family="Helvetica", size=13, weight="bold")).pack(anchor="w", pady=(12,4))
            f = tk.Frame(parent, bg=CARD, padx=16, pady=14)
            f.pack(fill="x")
            return f

        def field(parent, label, default="", row=None, col=0):
            var = tk.StringVar(value=default)
            tk.Label(parent, text=label+":", bg=CARD, fg="#94a3b8", font=lf, width=18, anchor="e").grid(row=row, column=col*2, padx=(8,4), pady=5, sticky="e")
            tk.Entry(parent, textvariable=var, font=ef, bg="#0f172a", fg=FG, insertbackground=FG, relief="flat", width=28).grid(row=row, column=col*2+1, padx=(0,16), pady=5, sticky="w", ipady=4)
            return var

        # Company info
        cf = section(inner, "📋 Company / From")
        self.company   = field(cf, "Company Name", "ACME Corp", 0, 0)
        self.email     = field(cf, "Email", "billing@acme.com", 0, 1)
        self.address   = field(cf, "Address", "123 Main St, City", 1, 0)
        self.phone     = field(cf, "Phone", "+1 555-0100", 1, 1)

        # Client info
        cl = section(inner, "👤 Client / Bill To")
        self.client    = field(cl, "Client Name", "John Doe", 0, 0)
        self.c_email   = field(cl, "Client Email", "john@example.com", 0, 1)
        self.c_address = field(cl, "Client Address", "456 Oak Ave, Town", 1, 0)

        # Invoice meta
        mf = section(inner, "📌 Invoice Details")
        self.inv_no  = field(mf, "Invoice #", f"INV-{datetime.date.today().strftime('%Y%m%d')}", 0, 0)
        self.inv_date= field(mf, "Date", str(datetime.date.today()), 0, 1)
        self.due_date= field(mf, "Due Date", str(datetime.date.today() + datetime.timedelta(days=30)), 1, 0)
        self.currency= field(mf, "Currency", "USD", 1, 1)

        # Items
        tk.Label(inner, text="🛒 Line Items", bg=BG, fg=ACCENT,
                 font=tkfont.Font(family="Helvetica", size=13, weight="bold")).pack(anchor="w", pady=(12,4))
        item_outer = tk.Frame(inner, bg=CARD, padx=12, pady=10)
        item_outer.pack(fill="x")

        item_add_f = tk.Frame(item_outer, bg=CARD)
        item_add_f.pack(fill="x")
        self.item_desc = tk.StringVar(value="Web Design")
        self.item_qty  = tk.StringVar(value="1")
        self.item_rate = tk.StringVar(value="500")
        for lbl, var, w in [("Description", self.item_desc, 22), ("Qty", self.item_qty, 6), ("Rate", self.item_rate, 10)]:
            f = tk.Frame(item_add_f, bg=CARD)
            f.pack(side="left", padx=4)
            tk.Label(f, text=lbl, bg=CARD, fg="#94a3b8", font=lf).pack(anchor="w")
            tk.Entry(f, textvariable=var, font=ef, bg="#0f172a", fg=FG,
                     insertbackground=FG, relief="flat", width=w).pack(ipady=4)

        tk.Button(item_add_f, text="➕ Add", command=self._add_item,
                  bg=GREEN, fg="white", relief="flat",
                  font=lf, padx=14, pady=10, cursor="hand2").pack(side="left", padx=8, pady=(20,0))

        self.items_listbox = tk.Listbox(item_outer, bg="#090f1a", fg=FG, font=ef,
                                        height=4, selectbackground=ACCENT, relief="flat",
                                        highlightthickness=0)
        self.items_listbox.pack(fill="x", pady=8)
        tk.Button(item_outer, text="🗑 Remove Selected", command=self._remove_item,
                  bg="#374151", fg="white", relief="flat", font=lf, padx=12, pady=4).pack(anchor="w")

        # Generate button
        tk.Button(self, text="📄  Generate PDF Invoice", command=self._generate,
                  bg=ACCENT, fg="#0f172a", relief="flat",
                  font=tkfont.Font(family="Helvetica", size=14, weight="bold"),
                  padx=30, pady=12, cursor="hand2").pack(pady=16)

        self.status = tk.Label(self, text="", bg=BG, fg=GREEN,
                               font=tkfont.Font(family="Helvetica", size=11))
        self.status.pack()

    def _add_item(self):
        desc = self.item_desc.get().strip()
        qty  = self.item_qty.get().strip()
        rate = self.item_rate.get().strip()
        if not all([desc, qty, rate]):
            return
        try:
            total = float(qty) * float(rate)
        except:
            messagebox.showerror("Error", "Invalid qty/rate")
            return
        self.items.append((desc, qty, rate, f"{total:.2f}"))
        self.items_listbox.insert("end", f"  {desc} | Qty:{qty} | Rate:{rate} | Total:{total:.2f}")

    def _remove_item(self):
        sel = self.items_listbox.curselection()
        if sel:
            idx = sel[0]
            self.items_listbox.delete(idx)
            del self.items[idx]

    def _generate(self):
        if not self.items:
            messagebox.showwarning("No Items", "Add at least one line item")
            return
        path = filedialog.asksaveasfilename(defaultextension=".pdf",
                                            filetypes=[("PDF", "*.pdf")],
                                            initialfile=f"{self.inv_no.get()}.pdf")
        if not path:
            return
        try:
            self._build_pdf(path)
            self.status.config(text=f"✅ Saved: {os.path.basename(path)}")
            os.startfile(path)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _build_pdf(self, path):
        doc = SimpleDocTemplate(path, pagesize=A4, rightMargin=20*mm, leftMargin=20*mm,
                                topMargin=20*mm, bottomMargin=20*mm)
        styles = getSampleStyleSheet()
        story  = []

        # Title
        title_style = ParagraphStyle("title", fontSize=28, textColor=colors.HexColor("#1e3a5f"),
                                     fontName="Helvetica-Bold", spaceAfter=4)
        story.append(Paragraph("INVOICE", title_style))
        story.append(Spacer(1, 6*mm))

        # Header table
        hdr_data = [
            [Paragraph(f"<b>{self.company.get()}</b>", styles["Normal"]),
             Paragraph(f"Invoice: <b>{self.inv_no.get()}</b>", styles["Normal"])],
            [self.address.get(),  f"Date: {self.inv_date.get()}"],
            [self.email.get(),    f"Due: {self.due_date.get()}"],
            [self.phone.get(),    ""],
        ]
        hdr = Table(hdr_data, colWidths=[90*mm, 90*mm])
        hdr.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("FONTSIZE",(0,0),(-1,-1),10)]))
        story.append(hdr)
        story.append(Spacer(1, 8*mm))

        # Bill to
        story.append(Paragraph(f"<b>Bill To:</b> {self.client.get()}", styles["Normal"]))
        story.append(Paragraph(self.c_address.get(), styles["Normal"]))
        story.append(Paragraph(self.c_email.get(), styles["Normal"]))
        story.append(Spacer(1, 8*mm))

        # Items table
        cur = self.currency.get()
        tbl_data = [["Description", "Qty", f"Rate ({cur})", f"Total ({cur})"]]
        total = 0
        for desc, qty, rate, t in self.items:
            tbl_data.append([desc, qty, rate, t])
            total += float(t)

        tbl_data.append(["", "", "TOTAL", f"{total:.2f}"])
        tbl = Table(tbl_data, colWidths=[95*mm, 25*mm, 35*mm, 35*mm])
        tbl.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0), colors.HexColor("#1e3a5f")),
            ("TEXTCOLOR",(0,0),(-1,0), colors.white),
            ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
            ("FONTSIZE",(0,0),(-1,-1),10),
            ("ROWBACKGROUNDS",(0,1),(-1,-2),[colors.HexColor("#f0f4ff"), colors.white]),
            ("BACKGROUND",(-2,-1),(-1,-1), colors.HexColor("#22c55e")),
            ("TEXTCOLOR",(-2,-1),(-1,-1), colors.white),
            ("FONTNAME",(-2,-1),(-1,-1),"Helvetica-Bold"),
            ("GRID",(0,0),(-1,-1), 0.5, colors.HexColor("#ddd")),
            ("ALIGN",(1,0),(1,-1),"CENTER"),
            ("ALIGN",(2,0),(-1,-1),"RIGHT"),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 10*mm))
        story.append(Paragraph("Thank you for your business!", styles["Normal"]))
        doc.build(story)


if __name__ == "__main__":
    InvoiceGenerator().mainloop()
