from __future__ import annotations
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from database import initialize, connect
from security import hash_password, verify_password

BG = '#10151d'; PANEL = '#192330'; BLUE = '#1687e8'; FG = '#edf3f8'; MUTED = '#a9b7c6'

class ZawawyFitApp:
    def __init__(self, root):
        self.root = root; self.root.title('Zawawy Fit | نظام الإدارة'); self.root.geometry('1120x720'); self.root.minsize(900, 600)
        self.root.configure(bg=BG)
        self.user = None
        self.style = ttk.Style(); self.style.theme_use('clam')
        self.style.configure('Treeview', background=PANEL, foreground=FG, fieldbackground=PANEL, rowheight=30)
        self.style.configure('Treeview.Heading', background='#243447', foreground=FG)
        self.style.configure('TCombobox', fieldbackground=PANEL, background=PANEL, foreground=FG)
        self.show_login()

    def clear(self):
        for w in self.root.winfo_children(): w.destroy()

    def label(self, parent, text, size=12, color=FG, bold=False):
        return tk.Label(parent, text=text, bg=parent.cget('bg'), fg=color, font=('Tahoma', size, 'bold' if bold else 'normal'))

    def entry(self, parent, show=None):
        return tk.Entry(parent, justify='right', bg='#263445', fg=FG, insertbackground=FG, relief='flat', font=('Tahoma', 12), show=show)

    def button(self, parent, text, command, primary=False):
        return tk.Button(parent, text=text, command=command, bg=BLUE if primary else '#2b3949', fg='white', activebackground='#116fbe', activeforeground='white', relief='flat', padx=16, pady=9, font=('Tahoma', 10, 'bold'), cursor='hand2')

    def show_login(self):
        self.clear()
        with connect() as con: count = con.execute('SELECT COUNT(*) FROM users').fetchone()[0]
        frame = tk.Frame(self.root, bg=PANEL, padx=42, pady=36); frame.place(relx=.5, rely=.5, anchor='center')
        self.label(frame, 'ZAWAWY FIT', 25, BLUE, True).pack(pady=(0,5))
        self.label(frame, 'نظام إدارة العملاء والاشتراكات', 13, FG).pack(pady=(0,24))
        if count == 0:
            self.label(frame, 'إنشاء حساب المالك الأساسي', 14, FG, True).pack(pady=8)
            self.label(frame, 'اسم المستخدم').pack(anchor='e'); self.username = self.entry(frame); self.username.pack(fill='x', pady=5)
            self.label(frame, 'الاسم الظاهر').pack(anchor='e'); self.display = self.entry(frame); self.display.pack(fill='x', pady=5)
            self.label(frame, 'كلمة المرور').pack(anchor='e'); self.password = self.entry(frame, '●'); self.password.pack(fill='x', pady=5)
            self.button(frame, 'إنشاء الحساب والدخول', self.create_owner, True).pack(fill='x', pady=(18,0))
        else:
            self.label(frame, 'تسجيل الدخول', 14, FG, True).pack(pady=8)
            self.label(frame, 'اسم المستخدم').pack(anchor='e'); self.username = self.entry(frame); self.username.pack(fill='x', pady=5)
            self.label(frame, 'كلمة المرور').pack(anchor='e'); self.password = self.entry(frame, '●'); self.password.pack(fill='x', pady=5)
            self.button(frame, 'دخول', self.login, True).pack(fill='x', pady=(18,0))
            self.password.bind('<Return>', lambda e: self.login())

    def create_owner(self):
        username, display, password = self.username.get().strip(), self.display.get().strip(), self.password.get()
        if not username or not display or len(password) < 8:
            messagebox.showwarning('بيانات غير مكتملة', 'أدخل اسم المستخدم والاسم الظاهر، واجعل كلمة المرور 8 أحرف على الأقل.'); return
        with connect() as con:
            con.execute('INSERT INTO users(username,display_name,password_hash,is_owner) VALUES(?,?,?,1)', (username, display, hash_password(password)))
            self.user = dict(con.execute('SELECT * FROM users WHERE username=?', (username,)).fetchone())
        self.show_dashboard()

    def login(self):
        with connect() as con: row = con.execute('SELECT * FROM users WHERE username=? AND is_active=1', (self.username.get().strip(),)).fetchone()
        if not row or not verify_password(self.password.get(), row['password_hash']):
            messagebox.showerror('تعذر الدخول', 'اسم المستخدم أو كلمة المرور غير صحيح.'); return
        self.user = dict(row); self.show_dashboard()

    def show_dashboard(self):
        self.clear()
        header = tk.Frame(self.root, bg='#0b1017', padx=22, pady=16); header.pack(fill='x')
        self.label(header, 'ZAWAWY FIT', 20, BLUE, True).pack(side='left')
        self.label(header, f"المستخدم: {self.user['display_name']}", 11, FG).pack(side='right')
        body = tk.Frame(self.root, bg=BG, padx=24, pady=22); body.pack(fill='both', expand=True)
        self.label(body, 'لوحة التحكم', 21, FG, True).pack(anchor='e', pady=(0,18))
        cards = tk.Frame(body, bg=BG); cards.pack(fill='x')
        for title, value in self.dashboard_stats():
            card = tk.Frame(cards, bg=PANEL, padx=18, pady=16); card.pack(side='right', fill='both', expand=True, padx=5)
            self.label(card, title, 10, MUTED).pack(anchor='e')
            self.label(card, value, 20, FG, True).pack(anchor='e', pady=(8,0))
        actions = tk.Frame(body, bg=BG); actions.pack(fill='x', pady=25)
        self.label(actions, 'اختصارات العمل', 15, FG, True).pack(anchor='e', pady=(0,12))
        grid = tk.Frame(actions, bg=BG); grid.pack(fill='x')
        buttons = [('إضافة عميل جديد', self.add_customer), ('قائمة العملاء', self.customer_list), ('تسجيل قياس InBody', self.measurement_placeholder), ('الاشتراكات', self.placeholder), ('الحسابات', self.placeholder), ('التقارير والإحصائيات', self.placeholder)]
        for i, (name, fn) in enumerate(buttons):
            b = self.button(grid, name, fn, i == 0); b.grid(row=i//3, column=2-(i%3), sticky='ew', padx=5, pady=5)
        for c in range(3): grid.columnconfigure(c, weight=1)
        self.label(body, 'هذه النسخة هي أساس التشغيل الأولي؛ سيتم استكمال الوحدات تدريجياً مع اختبار كل مرحلة.', 10, MUTED).pack(anchor='e', side='bottom')

    def dashboard_stats(self):
        with connect() as con:
            customers = con.execute('SELECT COUNT(*) FROM customers WHERE is_withdrawn=0').fetchone()[0]
            new = con.execute("SELECT COUNT(*) FROM customers WHERE registered_at=?", (date.today().isoformat(),)).fetchone()[0]
            due = con.execute("SELECT COUNT(*) FROM subscriptions WHERE status='active' AND paid_total < agreed_total").fetchone()[0]
        return [('العملاء المسجلون', str(customers)), ('عملاء اليوم', str(new)), ('اشتراكات عليها رصيد', str(due))]

    def add_customer(self):
        win = tk.Toplevel(self.root); win.title('إضافة عميل جديد'); win.configure(bg=BG); win.geometry('520x650'); win.transient(self.root)
        fields = {}
        form = tk.Frame(win, bg=PANEL, padx=22, pady=20); form.pack(fill='both', expand=True, padx=16, pady=16)
        self.label(form, 'بيانات العميل الأساسية', 16, BLUE, True).pack(anchor='e', pady=(0,12))
        specs = [('الاسم الكامل','name'), ('السن بالسنوات','age'), ('الطول (سم)','height'), ('رقم الهاتف (اختياري)','phone'), ('المدينة','city'), ('الدولة','country'), ('وزن البداية (اختياري)','weight')]
        for title, key in specs:
            self.label(form, title, 10, MUTED).pack(anchor='e', pady=(5,0)); ent=self.entry(form); ent.pack(fill='x', pady=3); fields[key]=ent
        self.label(form, 'النوع', 10, MUTED).pack(anchor='e', pady=(5,0))
        gender = ttk.Combobox(form, values=['ذكر','أنثى'], state='readonly', justify='right'); gender.set('ذكر'); gender.pack(fill='x', pady=3)
        chronic = tk.IntVar(value=0); tk.Checkbutton(form, text='يعاني من أمراض مزمنة', variable=chronic, bg=PANEL, fg=FG, selectcolor=BG, activebackground=PANEL).pack(anchor='e', pady=6)
        self.label(form, 'تفاصيل المرض (اختياري)', 10, MUTED).pack(anchor='e'); chronic_details=self.entry(form); chronic_details.pack(fill='x', pady=3)
        def save():
            name=fields['name'].get().strip()
            try: age=int(fields['age'].get()); height=float(fields['height'].get())
            except ValueError: messagebox.showwarning('تحقق من البيانات','السن والطول مطلوبان ويجب إدخالهما كأرقام.',parent=win); return
            if not name or age<=0 or height<=0: messagebox.showwarning('تحقق من البيانات','الاسم والسن والطول بيانات إلزامية.',parent=win); return
            weight=fields['weight'].get().strip()
            try: weight=float(weight) if weight else None
            except ValueError: messagebox.showwarning('تحقق من البيانات','وزن البداية يجب أن يكون رقماً.',parent=win); return
            today=date.today().isoformat()
            with connect() as con:
                cur=con.execute('''INSERT INTO customers(full_name,gender,age,height_cm,phone,city,country,chronic_condition,chronic_details,starting_weight,starting_weight_date,registered_at,created_by)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)''',(name,gender.get(),age,height,fields['phone'].get().strip() or None,fields['city'].get().strip() or None,fields['country'].get().strip() or None,chronic.get(),chronic_details.get().strip() or None,weight,today if weight else None,today,self.user['id']))
                cid=cur.lastrowid
                con.execute('INSERT INTO audit_log(user_id,action,entity_type,entity_id,new_values) VALUES(?,?,?,?,?)',(self.user['id'],'create','customer',cid,f'name={name}'))
            messagebox.showinfo('تم الحفظ',f'تم تسجيل العميل بنجاح. رقم العميل: {cid}',parent=win); win.destroy(); self.show_dashboard()
        self.button(form, 'حفظ العميل', save, True).pack(fill='x', pady=(15,0))

    def customer_list(self):
        win=tk.Toplevel(self.root); win.title('قائمة العملاء'); win.geometry('850x550'); win.configure(bg=BG)
        top=tk.Frame(win,bg=BG,padx=16,pady=12); top.pack(fill='x')
        self.label(top,'بحث بالاسم أو رقم العميل',11).pack(side='right',padx=8)
        search=self.entry(top); search.pack(side='right',fill='x',expand=True)
        cols=('id','name','gender','age','registered')
        tree=ttk.Treeview(win,columns=cols,show='headings')
        for col,title,width in [('id','ID',70),('name','اسم العميل',260),('gender','النوع',100),('age','السن',80),('registered','تاريخ التسجيل',150)]: tree.heading(col,text=title); tree.column(col,width=width,anchor='center')
        tree.pack(fill='both',expand=True,padx=16,pady=10)
        def refresh(*_):
            for item in tree.get_children(): tree.delete(item)
            q=search.get().strip()
            with connect() as con:
                rows=con.execute('SELECT id,full_name,gender,age,registered_at FROM customers WHERE full_name LIKE ? OR CAST(id AS TEXT) LIKE ? ORDER BY id DESC',(f'%{q}%',f'%{q}%')).fetchall()
            for r in rows: tree.insert('', 'end', values=(r['id'],r['full_name'],r['gender'],r['age'],r['registered_at']))
        search.bind('<KeyRelease>',refresh); refresh()

    def measurement_placeholder(self):
        messagebox.showinfo('قيد الاستكمال','سيتم بناء شاشة InBody بعد تثبيت دورة العميل والاختبارات الأساسية.')
    def placeholder(self):
        messagebox.showinfo('قيد الاستكمال','هذه الوحدة ضمن خطة التنفيذ التالية، ولم تُفعّل في النسخة الأولية بعد.')

if __name__ == '__main__':
    initialize()
    root=tk.Tk(); app=ZawawyFitApp(root); root.mainloop()
