import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, Toplevel
from datetime import datetime

conn = sqlite3.connect('babkina.db')
cursor = conn.cursor()

cart = {}  
current_user_id = None
current_user_name = None

root = tk.Tk()
root.title("Штукатурка - Строительный магазин")
root.geometry("1300x750")
root.configure(bg='#f5f5f5')


def show_login():
    login_window = Toplevel(root)
    login_window.title("Вход в магазин")
    login_window.geometry("400x350")
    login_window.configure(bg='#f0f0f0')
    login_window.transient(root)
    login_window.grab_set()
    
    tk.Label(login_window, text="ПРИВЕТ!", 
             font=('Arial', 16, 'bold'), bg='#f0f0f0', fg="#f6c6ff").pack(pady=20)
    
    tk.Label(login_window, text="логин (email):", font=('Arial', 11), bg='#f0f0f0').pack(pady=(20, 5))
    email_entry = tk.Entry(login_window, width=30, font=('Arial', 11))
    email_entry.pack()
    
    tk.Label(login_window, text="пароль:", font=('Arial', 11), bg='#f0f0f0').pack(pady=(10, 5))
    password_entry = tk.Entry(login_window, width=30, font=('Arial', 11), show="*")
    password_entry.pack()
    
    def do_login():
        global current_user_id, current_user_name
        
        email = email_entry.get().strip()
        password = password_entry.get().strip()
        
        if not email or not password:
            messagebox.showerror("Ошибка", "Введите email и пароль")
            return

        cursor.execute("""
            SELECT user_id, full_name FROM users 
            WHERE email = ? AND password_h = ?
        """, (email, password))
        
        user = cursor.fetchone()
        
        if user:
            current_user_id = user[0]
            current_user_name = user[1]
            login_window.destroy()

            user_label.config(text=f" {current_user_name}")
            load_products()
            
            messagebox.showinfo("Успех", f"Добро пожаловать, {current_user_name}!")
        else:
            messagebox.showerror("Ошибка", "Неверный email или пароль")
    
    tk.Button(login_window, text="Войти", command=do_login,
              bg="#81ffb5", fg='white', font=('Arial', 12, 'bold'), 
              padx=30, pady=10).pack(pady=20)

    tk.Label(login_window, text="Тестовые данные:\nevelina@mail.ru / hash123\ndrozd@mail.ru / hash456\nanna@mail.ru / hash789", 
             font=('Arial', 9), bg='#f0f0f0', fg='#7f8c8d').pack(pady=10)


def show_complaint_form():
    if not current_user_id:
        messagebox.showwarning("Внимание", "Сначала войдите в систему")
        return

    cursor.execute("""
        SELECT order_id, order_date, status, total_amount 
        FROM orders WHERE user_id = ?
    """, (current_user_id,))
    
    orders = cursor.fetchall()
    
    if not orders:
        messagebox.showwarning("Внимание", "У вас нет оформленных заказов для жалобы")
        return
    
    complaint_window = Toplevel(root)
    complaint_window.title("оформление жалобы")
    complaint_window.geometry("500x500")
    complaint_window.configure(bg='#f0f0f0')
    complaint_window.transient(root)
    complaint_window.grab_set()
    
    tk.Label(complaint_window, text="оформление жалобы / возврата", 
             font=('Arial', 14, 'bold'), bg='#f0f0f0', fg="#ff2cf4").pack(pady=15)

    tk.Label(complaint_window, text="Выберите заказ:", font=('Arial', 11), bg='#f0f0f0').pack(pady=(10, 5))
    
    order_frame = tk.Frame(complaint_window, bg='#f0f0f0')
    order_frame.pack()
    
    order_var = tk.StringVar()
    order_options = []
    order_ids = []
    
    for order in orders:
        order_id, order_date, status, total = order
        order_ids.append(order_id)
        order_options.append(f"заказ №{order_id} от {order_date} - {total} ₽ ({status})")
    
    order_combo = ttk.Combobox(order_frame, values=order_options, width=50, font=('Arial', 10))
    order_combo.pack()
    if order_options:
        order_combo.current(0)

    tk.Label(complaint_window, text="причина жалобы:", font=('Arial', 11), bg='#f0f0f0').pack(pady=(10, 5))
    
    reasons = [
        "товар поврежден при доставке",
        "не хватает товара в заказе",
        "товар не соответствует описанию",
        "не подошел размер/характеристики",
        "просроченная доставка",
        "другая причина"
    ]
    
    reason_var = tk.StringVar()
    reason_combo = ttk.Combobox(complaint_window, values=reasons, width=50, font=('Arial', 10))
    reason_combo.pack()
    reason_combo.current(0)

    tk.Label(complaint_window, text="детали жалобы:", font=('Arial', 11), bg='#f0f0f0').pack(pady=(10, 5))
    details_text = tk.Text(complaint_window, height=6, width=50, font=('Arial', 10))
    details_text.pack(pady=5)
    details_text.insert('1.0', "опишите подробнее проблему...")
    
    def submit_complaint():
        if not order_combo.get():
            messagebox.showerror("Ошибка", "Выберите заказ")
            return
        
        selected_index = order_combo.current()
        if selected_index < 0:
            messagebox.showerror("Ошибка", "Выберите заказ")
            return
        
        order_id = order_ids[selected_index]
        reason = reason_combo.get()
        details = details_text.get('1.0', tk.END).strip()
        
        if not details or details == "опишите подробнее проблему...":
            details = reason

        cursor.execute("SELECT MAX(claim_id) FROM claims_returns")
        max_id = cursor.fetchone()[0]
        claim_id = (max_id or 0) + 1
        
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        cursor.execute("""
            INSERT INTO claims_returns (claim_id, order_id, user_id, reason, status, created_at, resolved_at, resolution)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (claim_id, order_id, current_user_id, f"{reason}: {details}", "в обработке", now, None, None))
        
        conn.commit()
        
        messagebox.showinfo("Успех", f"Жалоба №{claim_id} отправлена!\n\nСтатус: в обработке\nС вами свяжутся в ближайшее время.")
        complaint_window.destroy()
    
    btn_frame = tk.Frame(complaint_window, bg='#f0f0f0')
    btn_frame.pack(pady=20)
    
    tk.Button(btn_frame, text="отправить жалобу", command=submit_complaint,
              bg="#ff3b3b", fg='white', font=('Arial', 12, 'bold'), 
              padx=20, pady=10).pack()

def show_my_complaints():
    if not current_user_id:
        messagebox.showwarning("Внимание", "Сначала войдите в систему")
        return
    
    cursor.execute("""
        SELECT claim_id, order_id, reason, status, created_at, resolved_at, resolution
        FROM claims_returns WHERE user_id = ?
        ORDER BY created_at DESC
    """, (current_user_id,))
    
    complaints = cursor.fetchall()
    
    if not complaints:
        messagebox.showinfo("Информация", "У вас нет оформленных жалоб")
        return
    
    complaints_window = Toplevel(root)
    complaints_window.title("мои жалобы")
    complaints_window.geometry("700x500")
    complaints_window.configure(bg='#f0f0f0')
    
    tk.Label(complaints_window, text="мои жалобы и возвраты", 
             font=('Arial', 14, 'bold'), bg='#f0f0f0', fg="#85d8ff").pack(pady=10)
    columns = ('ID', 'Заказ', 'Причина', 'Статус', 'Дата', 'Решение')
    tree = ttk.Treeview(complaints_window, columns=columns, show='headings', height=15)
    
    for col in columns:
        tree.heading(col, text=col)
        tree.column(col, width=120)
    
    tree.column('причина', width=250)
    tree.column('решение', width=150)
    
    for complaint in complaints:
     claim_id, order_id, reason, status, created_at, resolved_at, resolution = complaint
    tree.insert('', 'end', values=(
        claim_id, order_id, reason[:50], status,
        created_at[:10], (resolution or "-")[:50]
    ))
    
    tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    tk.Button(complaints_window, text="Закрыть", command=complaints_window.destroy,
              bg='#95a5a6', fg='white', font=('Arial', 10)).pack(pady=10)

def load_products():
    for widget in products_frame.winfo_children():
        widget.destroy()
    
    cursor.execute("SELECT product_id, name, description, price, stock_quantity FROM products")
    products = cursor.fetchall()

    row = 0
    col = 0
    for product in products:
        if col == 0:
            row_frame = tk.Frame(products_frame, bg='#f5f5f5')
            row_frame.pack(fill=tk.X, pady=10)
        
        create_card(row_frame, product)
        
        col += 1
        if col >= 3:
            col = 0
    
    status_label.config(text=f"Товаров: {len(products)}")

def create_card(parent, product):
    product_id, name, desc, price, stock = product

    card = tk.Frame(parent, bg='white', relief=tk.RAISED, bd=1, padx=15, pady=15)
    card.pack(side=tk.LEFT, padx=10, fill=tk.BOTH, expand=True)

    tk.Label(card, text=name, font=('Arial', 13, 'bold'), bg='white', 
             fg="#45ffef").pack(anchor=tk.W, pady=(0, 5))

    tk.Label(card, text=desc, font=('Arial', 9), bg='white', 
             fg="#6df5ff", wraplength=200).pack(anchor=tk.W, pady=(0, 10))

    tk.Label(card, text=f"{int(price)} ₽", font=('Arial', 18, 'bold'), 
             bg='white', fg="#ff442f").pack(anchor=tk.W, pady=(5, 5))

    if stock > 10:
        stock_text = f"в наличии: {stock}"
        stock_color = "#55ff9c"
    elif stock > 0:
        stock_text = f"осталось: {stock}"
        stock_color = "#f4caff"
    else:
        stock_text = "нет в наличии"
        stock_color = "#6b43ff"
    
    tk.Label(card, text=stock_text, font=('Arial', 9), 
             bg='white', fg=stock_color).pack(anchor=tk.W)

    qty_frame = tk.Frame(card, bg='white')
    qty_frame.pack(fill=tk.X, pady=(10, 5))
    
    tk.Label(qty_frame, text="кол-во:", bg='white').pack(side=tk.LEFT)
    
    qty_var = tk.StringVar(value="1")
    qty_spin = tk.Spinbox(qty_frame, from_=1, to=stock, textvariable=qty_var, 
                          width=8, font=('Arial', 10))
    qty_spin.pack(side=tk.LEFT, padx=10)

    btn = tk.Button(card, text="в корзину", 
                    command=lambda: add_to_cart(product_id, name, price, stock, qty_var),
                    bg="#35ff89", fg='white', font=('Arial', 10, 'bold'), 
                    padx=10, pady=5, cursor='hand2')
    btn.pack(fill=tk.X, pady=(5, 0))

def add_to_cart(product_id, name, price, stock, qty_var):
    if not current_user_id:
        messagebox.showwarning("Внимание", "Сначала войдите в систему")
        return
    
    try:
        qty = int(qty_var.get())
        if qty <= 0:
            raise ValueError
    except:
        messagebox.showerror("Ошибка", "Введите правильное количество")
        return
    
    if qty > stock:
        messagebox.showerror("Ошибка", f"На складе только {stock} шт.")
        return
    
    if product_id in cart:
        if cart[product_id]['quantity'] + qty > stock:
            messagebox.showerror("Ошибка", f"Нельзя добавить больше {stock} шт.")
            return
        cart[product_id]['quantity'] += qty
    else:
        cart[product_id] = {
            'name': name,
            'price': price,
            'quantity': qty
        }
    
    update_cart()
    status_label.config(text=f"✓ {name} добавлен в корзину ({qty} шт.)")
    qty_var.set("1")

def update_cart():
    cart_listbox.delete(0, tk.END)
    total = 0
    
    for item in cart.values():
        item_total = item['price'] * item['quantity']
        total += item_total
        cart_listbox.insert(tk.END, f"{item['name']} x {item['quantity']} = {item_total} ₽")
    
    total_label.config(text=f"{total} ₽")

def remove_from_cart():
    selected = cart_listbox.curselection()
    if not selected:
        messagebox.showwarning("Внимание", "Выберите товар в корзине")
        return
    
    index = selected[0]
    product_id = list(cart.keys())[index]
    name = cart[product_id]['name']
    
    if messagebox.askyesno("Удаление", f"Удалить '{name}' из корзины?"):
        del cart[product_id]
        update_cart()
        status_label.config(text=f"✓ {name} удален из корзины")

def clear_cart():
    if not cart:
        return
    if messagebox.askyesno("очистка", "очистить всю корзину?"):
        cart.clear()
        update_cart()
        status_label.config(text="корзина очищена")

def search_products():
    search_text = search_entry.get().strip()
    if not search_text:
        load_products()
        return
    
    for widget in products_frame.winfo_children():
        widget.destroy()
    
    cursor.execute("""
        SELECT product_id, name, description, price, stock_quantity 
        FROM products 
        WHERE name LIKE ? OR description LIKE ?
    """, (f'%{search_text}%', f'%{search_text}%'))
    
    products = cursor.fetchall()
    
    if not products:
        tk.Label(products_frame, text="ничего не найдено", 
                font=('Arial', 20), bg='#f5f5f5', fg='#999').pack(pady=100)
        return
    
    row = 0
    col = 0
    for product in products:
        if col == 0:
            row_frame = tk.Frame(products_frame, bg='#f5f5f5')
            row_frame.pack(fill=tk.X, pady=10)
        create_card(row_frame, product)
        col += 1
        if col >= 3:
            col = 0
    
    status_label.config(text=f"Найдено: {len(products)}")

def checkout():
    if not current_user_id:
        messagebox.showwarning("Внимание", "Сначала войдите в систему")
        return
    
    if not cart:
        messagebox.showwarning("Внимание", "Корзина пуста")
        return
    
    dialog = Toplevel(root)
    dialog.title("оформление заказа")
    dialog.geometry("500x600")
    dialog.configure(bg='#f5f5f5')
    
    tk.Label(dialog, text="оформление заказа", 
            font=('Arial', 18, 'bold'), bg='#f5f5f5').pack(pady=20)
    
    order_text = tk.Text(dialog, height=10, font=('Arial', 10))
    order_text.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    total = 0
    for item in cart.values():
        item_total = item['price'] * item['quantity']
        total += item_total
        order_text.insert(tk.END, f"{item['name']} x {item['quantity']} = {item_total} ₽\n")
    
    order_text.insert(tk.END, f"\n{'='*30}\n")
    order_text.insert(tk.END, f"ИТОГО: {total} ₽\n")
    order_text.config(state='disabled')
    
    tk.Label(dialog, text="адрес доставки:", bg='#f5f5f5').pack(anchor=tk.W, padx=20)
    address_entry = tk.Text(dialog, height=3, font=('Arial', 10))
    address_entry.pack(fill=tk.X, padx=20, pady=5)
    address_entry.insert('1.0', "ул. Строителей, д.15, кв.8")
    
    def confirm():
        address = address_entry.get('1.0', tk.END).strip()
        if not address:
            messagebox.showerror("Ошибка", "Введите адрес")
            return
        
        try:
            cursor.execute("SELECT MAX(order_id) FROM orders")
            max_id = cursor.fetchone()[0]
            order_id = (max_id or 100) + 1
            
            now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            cursor.execute("""
                INSERT INTO orders (order_id, user_id, order_date, status, delivery_address, total_amount, payment_status)
                VALUES (?, ?, ?, 'В обработке', ?, ?, 'не оплачено')
            """, (order_id, current_user_id, now, address, total))
            
            for product_id, item in cart.items():
                cursor.execute("""
                    INSERT INTO order_items (order_id, product_id, quantity, price_at_order)
                    VALUES (?, ?, ?, ?)
                """, (order_id, product_id, item['quantity'], item['price']))
                
                cursor.execute("""
                    UPDATE products SET stock_quantity = stock_quantity - ? 
                    WHERE product_id = ?
                """, (item['quantity'], product_id))
            
            conn.commit()
            
            cart.clear()
            update_cart()
            load_products()
            
            dialog.destroy()
            messagebox.showinfo("Успех", f"Заказ №{order_id} оформлен!\nСпасибо за покупку!")
            status_label.config(text=f"Заказ №{order_id} оформлен")
            
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
    
    tk.Button(dialog, text="подтвердить заказ", command=confirm,
             bg='#27ae60', fg='white', font=('Arial', 12, 'bold'), 
             padx=30, pady=10).pack(pady=20)

header = tk.Frame(root, bg="#f79dff", height=80)
header.pack(fill=tk.X)

tk.Label(header, text="ШТУКАТУРКА", 
         font=('Arial', 22, 'bold'), bg="#a6a6ff", fg="#00ffdd").pack(side=tk.LEFT, padx=30, pady=20)

user_label = tk.Label(header, text="не авторизован", 
                      font=('Arial', 12), bg="#5f5fff", fg='white')
user_label.pack(side=tk.RIGHT, padx=30)

btn_frame = tk.Frame(header, bg="#5d5dff")
btn_frame.pack(side=tk.RIGHT, padx=20)

tk.Button(btn_frame, text="войти", command=show_login,
          bg="#54bbff", fg='white', font=('Arial', 10, 'bold'), 
          padx=10, pady=5, cursor='hand2').pack(side=tk.LEFT, padx=2)

tk.Button(btn_frame, text="жалоба", command=show_complaint_form,
          bg="#4bfff0", fg='white', font=('Arial', 10, 'bold'), 
          padx=10, pady=5, cursor='hand2').pack(side=tk.LEFT, padx=2)

tk.Button(btn_frame, text="мои жалобы", command=show_my_complaints,
          bg="#ff3f9f", fg='white', font=('Arial', 10, 'bold'), 
          padx=10, pady=5, cursor='hand2').pack(side=tk.LEFT, padx=2)

search_frame = tk.Frame(root, bg='#f5f5f5')
search_frame.pack(fill=tk.X, padx=20, pady=10)

tk.Label(search_frame, text="поиск:", font=('Arial', 11), bg='#f5f5f5').pack(side=tk.LEFT)
search_entry = tk.Entry(search_frame, width=30, font=('Arial', 11))
search_entry.pack(side=tk.LEFT, padx=10)
search_entry.bind('<Return>', lambda e: search_products())

tk.Button(search_frame, text="найти", command=search_products,
          bg="#40b3ff", fg='white', font=('Arial', 10)).pack(side=tk.LEFT, padx=2)
tk.Button(search_frame, text="сброс", command=load_products,
          bg='#95a5a6', fg='white', font=('Arial', 10)).pack(side=tk.LEFT)

main = tk.Frame(root, bg='#f5f5f5')
main.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

left_area = tk.Frame(main, bg='#f5f5f5')
left_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

canvas = tk.Canvas(left_area, bg='#f5f5f5', highlightthickness=0)
scrollbar = tk.Scrollbar(left_area, orient=tk.VERTICAL, command=canvas.yview)
scrollable_frame = tk.Frame(canvas, bg='#f5f5f5')

scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
canvas.configure(yscrollcommand=scrollbar.set)

canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

products_frame = tk.Frame(scrollable_frame, bg='#f5f5f5')
products_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

right_area = tk.Frame(main, bg='white', relief=tk.RAISED, bd=1, width=350)
right_area.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
right_area.pack_propagate(False)

tk.Label(right_area, text="корзина", 
         font=('Arial', 16, 'bold'), bg="#6efff3", fg='white').pack(fill=tk.X, pady=10)

cart_listbox = tk.Listbox(right_area, font=('Arial', 10), height=12)
cart_listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

total_label = tk.Label(right_area, text="0 ₽", font=('Arial', 20, 'bold'), 
                       bg='white', fg="#81dbff")
total_label.pack(pady=5)

tk.Button(right_area, text="удалить выбранное", command=remove_from_cart,
          bg="#57ffc7", fg='white', font=('Arial', 10)).pack(fill=tk.X, padx=10, pady=5)

tk.Button(right_area, text="очистить корзину", command=clear_cart,
          bg="#6ef5ff", fg='white', font=('Arial', 10)).pack(fill=tk.X, padx=10, pady=5)

tk.Button(right_area, text="оформить заказ", command=checkout,
          bg="#ff00ea", fg='white', font=('Arial', 12, 'bold'), 
          padx=20, pady=10).pack(fill=tk.X, padx=10, pady=10)

status_label = tk.Label(root, text="Добро пожаловать! Войдите в систему", 
                        bd=1, relief=tk.SUNKEN, anchor=tk.W)
status_label.pack(side=tk.BOTTOM, fill=tk.X)

def on_mousewheel(event):
    canvas.yview_scroll(int(-1*(event.delta/120)), "units")

canvas.bind_all("<MouseWheel>", on_mousewheel)

load_products()
root.mainloop()

conn.close()