import streamlit as st
import sqlite3
import pandas as pd

# --- CONFIGURATION & DATABASE SETUP ---
# ตั้งค่าหน้าเว็บให้แสดงผลแบบกว้าง (Wide mode) เพื่อความสวยงาม
st.set_page_config(page_title="Snack Shop & Admin System", layout="wide")

def init_db():
    """ฟังก์ชันสร้างฐานข้อมูลและตารางเริ่มต้นหากยังไม่มีในระบบ"""
    conn = sqlite3.connect('shop.db')
    c = conn.cursor()
    # 1. ตารางเก็บข้อมูลสินค้า (ขนม)
    c.execute('''
        CREATE TABLE IF NOT EXISTS snacks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            image_url TEXT,
            price REAL NOT NULL,
            cost REAL NOT NULL,
            quantity INTEGER NOT NULL
        )
    ''')
    # 2. ตารางบันทึกประวัติการขาย (เพื่อใช้นำไปคำนวณกำไร)
    c.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            snack_id INTEGER,
            snack_name TEXT,
            quantity_sold INTEGER,
            total_revenue REAL,
            total_cost REAL,
            profit REAL,
            sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

# เรียกใช้งานฟังก์ชันสร้างฐานข้อมูล
init_db()

def get_connection():
    """ฟังก์ชันสำหรับเชื่อมต่อฐานข้อมูล"""
    return sqlite3.connect('shop.db')

# --- NAVIGATION SIDEBAR ---
# สร้างเมนูด้านซ้ายเพื่อสลับหน้าต่างระหว่าง ลูกค้า กับ เจ้าของร้าน
st.sidebar.title("🏪 เมนูระบบร้านค้า")
page = st.sidebar.radio("เลือกหน้าต่าง:", ["หน้าแรก (สำหรับลูกค้า)", "ระบบหลังบ้าน (สำหรับเจ้าของร้าน)"])


# ==========================================
# 1. หน้าแรก (สำหรับลูกค้า)
# ==========================================
if page == "หน้าแรก (สำหรับลูกค้า)":
    st.title("🍩 ร้านขนมแสนอร่อย")
    st.subheader("รายการขนมพร้อมเสิร์ฟ")
    st.write("---")
    
    # ดึงข้อมูลสินค้าทั้งหมดจากฐานข้อมูลมาแสดงผล
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM snacks", conn)
    conn.close()
    
    if df.empty:
        st.info("ขออภัย ตอนนี้ยังไม่มีสินค้าในร้านค้า (เจ้าของร้านต้องไปเพิ่มสินค้าที่ระบบหลังบ้านก่อนนะครับ)")
    else:
        # แบ่งหน้าจอเป็น Grid 3 คอลัมน์สำหรับแสดงรูปและข้อมูลขนม
        cols = st.columns(3)
        for idx, row in df.iterrows():
            with cols[idx % 3]:
                st.write(f"### {row['name']}")
                
                # ตรวจสอบรูปภาพ หากไม่มี URL ให้ใช้รูปภาพ Placeholder แทน
                img_path = row['image_url'] if row['image_url'] else "https://via.placeholder.com/150"
                st.image(img_path, use_container_width=True)
                
                st.write(f"💰 **ราคา:** {row['price']:.2f} บาท")
                
                # ตรวจสอบว่าสินค้าเหลืออยู่หรือไม่
                if row['quantity'] > 0:
                    st.success(f"📦 **คงเหลือ:** {row['quantity']} ชิ้น")
                    
                    # ปุ่มซื้อสินค้า
                    if st.button(f"🛒 ซื้อ {row['name']}", key=f"buy_{row['id']}"):
                        conn = get_connection()
                        c = conn.cursor()
                        
                        # 1. หักจำนวนสินค้าในสต็อกออก 1 ชิ้น
                        new_qty = row['quantity'] - 1
                        c.execute("UPDATE snacks SET quantity = ? WHERE id = ?", (new_qty, row['id']))
                        
                        # 2. บันทึกข้อมูลลงประวัติการขาย และคำนวณกำไร (ราคาขาย - ต้นทุน)
                        profit = row['price'] - row['cost']
                        c.execute('''
                            INSERT INTO sales (snack_id, snack_name, quantity_sold, total_revenue, total_cost, profit)
                            VALUES (?, ?, 1, ?, ?, ?)
                        ''', (row['id'], row['name'], row['price'], row['cost'], profit))
                        
                        conn.commit()
                        conn.close()
                        
                        # แสดงข้อความแจ้งเตือนความสำเร็จและรีเฟรชหน้าเว็บ
                        st.toast(f"🎉 ซื้อ {row['name']} สำเร็จแล้ว!")
                        st.rerun()
                else:
                    st.error("❌ สินค้าหมดชั่วคราว")
                st.write("---")


# ==========================================
# 2. ระบบหลังบ้าน (สำหรับเจ้าของร้าน)
# ==========================================
else:
    st.title("⚙️ ระบบจัดการหลังบ้าน (Owner Dashboard)")
    
    # แยกส่วนการทำงานของเจ้าของร้านออกเป็น 3 แท็บย่อย
    tab1, tab2, tab3 = st.tabs(["📊 สรุปยอดขาย & กำไร", "📦 จัดการสต็อกสินค้า", "🆕 เพิ่มสินค้าใหม่"])
    
    # ---- TAB 1: สรุปยอดขาย & กำไร ----
    with tab1:
        st.header("📈 รายงานการเงินของร้าน")
        conn = get_connection()
        df_sales = pd.read_sql_query("SELECT * FROM sales", conn)
        conn.close()
        
        if df_sales.empty:
            st.info("ยังไม่มีข้อมูลการขายในขณะนี้ เมื่อมีลูกค้ามากดซื้อ ข้อมูลจะคำนวณให้ทันทีครับ")
        else:
            # คำนวณผลรวมการเงิน
            total_revenue = df_sales['total_revenue'].sum()
            total_cost = df_sales['total_cost'].sum()
            total_profit = df_sales['profit'].sum()
            
            # แสดงกล่องข้อความสรุปตัวเลขทางการเงินแบบสวยงาม
            col_m1, col_m2, col_m3 = st.columns(3)
            col_m1.metric("💰 ยอดขายรวม (รายได้)", f"{total_revenue:,.2f} บาท")
            col_m2.metric("📉 ต้นทุนรวมของชิ้นที่ขายได้", f"{total_cost:,.2f} บาท")
            col_m3.metric("🔥 กำไรสุทธิที่ได้", f"{total_profit:,.2f} บาท", delta=f"{total_profit:,.2f}")
            
            st.write("### 📜 รายการประวัติการขายอย่างละเอียด")
            st.dataframe(df_sales[['sale_date', 'snack_name', 'quantity_sold', 'total_revenue', 'total_cost', 'profit']], use_container_width=True)

    # ---- TAB 2: ปรับจำนวนสินค้า หรือ ลบสินค้า ----
    with tab2:
        st.header("📦 จัดการสต็อกสินค้าที่มีอยู่")
        conn = get_connection()
        df_stock = pd.read_sql_query("SELECT * FROM snacks", conn)
        conn.close()
        
        if df_stock.empty:
            st.info("ไม่มีสินค้าในคลังให้จัดการ กรุณาไปที่แท็บ 'เพิ่มสินค้าใหม่' ก่อนครับ")
        else:
            for idx, row in df_stock.iterrows():
                with st.container():
                    # แบ่งแถวในการแสดงผลและปรับค่า
                    col_name, col_qty, col_btn, col_del = st.columns([3, 2, 3, 2])
                    
                    col_name.write(f"**{row['name']}** \n(ต้นทุน: {row['cost']:.2f} บ. | ราคาขาย: {row['price']:.2f} บ.)")
                    col_qty.write(f"คงเหลือในร้าน: **{row['quantity']}** ชิ้น")
                    
                    # ช่องกรอกเพื่อปรับเปลี่ยนจำนวนสต็อกสินค้า
                    with col_btn:
                        new_amount = st.number_input(f"ปรับจำนวน", min_value=0, value=row['quantity'], key=f"edit_qty_{row['id']}", label_visibility="collapsed")
                        if new_amount != row['quantity']:
                            if st.button("บันทึกจำนวนใหม่", key=f"save_btn_{row['id']}"):
                                conn = get_connection()
                                c = conn.cursor()
                                c.execute("UPDATE snacks SET quantity = ? WHERE id = ?", (new_amount, row['id']))
                                conn.commit()
                                conn.close()
                                st.success(f"อัปเดตสต็อก {row['name']} สำเร็จ!")
                                st.rerun()
                                
                    # ปุ่มสำหรับลบสินค้ารายการนั้นๆ ออกจากร้านค้า
                    with col_del:
                        if st.button("🗑️ ลบสินค้า", key=f"del_{row['id']}", type="secondary"):
                            conn = get_connection()
                            c = conn.cursor()
                            c.execute("DELETE FROM snacks WHERE id = ?", (row['id'],))
                            conn.commit()
                            conn.close()
                            st.error(f"ลบ {row['name']} ออกจากระบบแล้ว")
                            st.rerun()
                st.write("---")

    # ---- TAB 3: เพิ่มสินค้าใหม่ ----
    with tab3:
        st.header("✨ เพิ่มขนมรายการใหม่เข้าสู่ร้าน")
        # ใช้ Form เพื่อป้องกันไม่ให้หน้าเว็บรีเฟรชทุกครั้งที่พิมพ์ข้อความ
        with st.form("add_snack_form", clear_on_submit=True):
            snack_name = st.text_input("📝 ชื่อขนม:")
            image_url = st.text_input("🖼️ URL รูปภาพขนม (เช่น https://.../pic.jpg):", placeholder="หากไม่มีรูป ให้เว้นว่างไว้ระบบจะใส่รูปตัวอย่างให้แทน")
            
            col_p, col_c, col_q = st.columns(3)
            price = col_p.number_input("💰 ราคาขายต่อชิ้น (บาท):", min_value=0.0, step=1.0)
            cost = col_c.number_input("📉 ต้นทุนเริ่มต้นต่อชิ้น (บาท):", min_value=0.0, step=1.0)
            quantity = col_q.number_input("📦 จำนวนสินค้าเริ่มต้น (ชิ้น):", min_value=0, step=1)
            
            submit_btn = st.form_submit_button("➕ เพิ่มสินค้าเข้าสู่ระบบ")
            
            if submit_btn:
                if snack_name:
                    conn = get_connection()
                    c = conn.cursor()
                    c.execute('''
                        INSERT INTO snacks (name, image_url, price, cost, quantity)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (snack_name, image_url, price, cost, quantity))
                    conn.commit()
                    conn.close()
                    st.success(f"🎉 เพิ่ม '{snack_name}' เข้าสู่ร้านค้าเรียบร้อยแล้ว!")
                    st.rerun()
                else:
                    st.error("⚠️ กรุณากรอกชื่อขนมก่อนกดยืนยันด้วยครับ")