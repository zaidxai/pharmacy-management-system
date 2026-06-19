import sqlite3
from datetime import datetime

class Database:

    def __init__(self, db_name="pharmacy.db"):
        self.db_name = db_name
        self._create_tables()

    # ---------------------- INTERNAL UTIL ----------------------

    def _connect(self):
        conn = sqlite3.connect(self.db_name)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _create_tables(self):
        """Create all necessary tables"""
        conn = self._connect()
        cursor = conn.cursor()

        # Medicines Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS medicines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                batch TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                expiry TEXT NOT NULL,
                UNIQUE(name, batch)
            )
        """)

        # Sales Table - UPDATED with customer_name field
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_number TEXT UNIQUE NOT NULL,
                customer_name TEXT DEFAULT 'Walk-in Customer',
                total_amount REAL NOT NULL,
                discount REAL DEFAULT 0,
                net_amount REAL NOT NULL,
                payment_method TEXT DEFAULT 'Cash',
                sale_date TEXT NOT NULL
            )
        """)

        # Sale Items Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sale_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sale_id INTEGER NOT NULL,
                medicine_id INTEGER NOT NULL,
                medicine_name TEXT NOT NULL,
                batch_number TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                total_price REAL NOT NULL,
                FOREIGN KEY(sale_id) REFERENCES sales(id) ON DELETE CASCADE,
                FOREIGN KEY(medicine_id) REFERENCES medicines(id)
            )
        """)

        conn.commit()
        conn.close()

    # ---------------------- MEDICINE FUNCTIONS ----------------------

    def insert_medicine(self, name, batch, quantity, price, expiry):
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO medicines (name, batch, quantity, price, expiry)
            VALUES (?, ?, ?, ?, ?)
        """, (name, batch, quantity, price, expiry))
        conn.commit()
        conn.close()

    def fetch_all_medicines(self):
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM medicines ORDER BY name")
        rows = cursor.fetchall()
        conn.close()
        return rows

    def search_medicine_by_name(self, name):
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM medicines WHERE name LIKE ?", (f'%{name}%',))
        rows = cursor.fetchall()
        conn.close()
        return rows

    def get_medicine_by_id(self, med_id):
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM medicines WHERE id=?", (med_id,))
        row = cursor.fetchone()
        conn.close()
        return row

    def get_medicine_by_batch(self, medicine_id, batch):
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM medicines WHERE id=? AND batch=?", (medicine_id, batch))
        row = cursor.fetchone()
        conn.close()
        return row

    def update_medicine_quantity(self, medicine_id, batch, qty):
        """Prevent negative stock"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE medicines 
            SET quantity = quantity - ?
            WHERE id = ? AND batch = ? AND quantity >= ?
        """, (qty, medicine_id, batch, qty))

        updated = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return updated  # True = success, False = not enough stock

    # ---------------------- SALES FUNCTIONS ----------------------

    def create_sale(self, sale_data, sale_items):
        """
        sale_data: {
            invoice_number, customer_name, total_amount, discount, net_amount,
            payment_method, sale_date
        }

        sale_items: [
            {
                medicine_id, medicine_name, batch_number,
                quantity, unit_price, total_price
            }
        ]
        """
        conn = self._connect()
        cursor = conn.cursor()

        try:
            # Insert sale
            cursor.execute("""
                INSERT INTO sales 
                (invoice_number, customer_name, total_amount, discount, net_amount, payment_method, sale_date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                sale_data["invoice_number"],
                sale_data.get("customer_name", "Walk-in Customer"),
                sale_data["total_amount"],
                sale_data.get("discount", 0),
                sale_data["net_amount"],
                sale_data.get("payment_method", "Cash"),
                sale_data["sale_date"]
            ))

            sale_id = cursor.lastrowid

            # Insert items + update stock
            for item in sale_items:

                # Stock check - FIXED TYPE COMPARISON
                cursor.execute("""
                    SELECT quantity FROM medicines 
                    WHERE id=? AND batch=?
                """, (item["medicine_id"], item["batch_number"]))

                result = cursor.fetchone()
                if not result:
                    raise Exception(f"Medicine {item['medicine_name']} (Batch: {item['batch_number']}) not found")
                
                # Convert both to int for comparison
                try:
                    current_stock = int(result[0])
                    requested_quantity = int(item["quantity"])
                except (ValueError, TypeError) as e:
                    raise Exception(f"Invalid quantity type for {item['medicine_name']}: {e}")
                
                if current_stock < requested_quantity:
                    raise Exception(f"Not enough stock for {item['medicine_name']}. Available: {current_stock}, Requested: {requested_quantity}")

                # Insert sale item
                cursor.execute("""
                    INSERT INTO sale_items 
                    (sale_id, medicine_id, medicine_name, batch_number, quantity, unit_price, total_price)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    sale_id,
                    item["medicine_id"],
                    item["medicine_name"],
                    item["batch_number"],
                    item["quantity"],  # This should already be int
                    item["unit_price"],
                    item["total_price"]
                ))

                # Update stock - ensure quantity is int
                cursor.execute("""
                    UPDATE medicines
                    SET quantity = quantity - ?
                    WHERE id=? AND batch=?
                """, (requested_quantity, item["medicine_id"], item["batch_number"]))

            conn.commit()
            return sale_id

        except Exception as e:
            conn.rollback()
            raise e

        finally:
            conn.close()

    def get_sale_details(self, sale_id):
        conn = self._connect()
        cursor = conn.cursor()

        # Sale info
        cursor.execute("SELECT * FROM sales WHERE id=?", (sale_id,))
        sale = cursor.fetchone()

        # Items list
        cursor.execute("""
            SELECT si.*, m.expiry 
            FROM sale_items si
            JOIN medicines m ON m.id = si.medicine_id
            WHERE si.sale_id=?
        """, (sale_id,))
        items = cursor.fetchall()

        conn.close()
        return sale, items

    def get_daily_sales(self, date):
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                COUNT(DISTINCT s.id) as total_sales,
                SUM(s.net_amount) as total_amount,
                SUM(si.quantity) as total_quantity
            FROM sales s
            LEFT JOIN sale_items si ON si.sale_id = s.id
            WHERE DATE(s.sale_date) = ?
        """, (date,))
        data = cursor.fetchone()
        conn.close()
        return data

    def get_sales_by_date_range(self, start_date, end_date):
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                DATE(s.sale_date) as sale_date,
                COUNT(DISTINCT s.id) as total_orders,
                SUM(s.net_amount) as total_amount,
                SUM(si.quantity) as total_items
            FROM sales s
            LEFT JOIN sale_items si ON si.sale_id = s.id
            WHERE DATE(s.sale_date) BETWEEN ? AND ?
            GROUP BY DATE(s.sale_date)
            ORDER BY sale_date DESC
        """, (start_date, end_date))
        rows = cursor.fetchall()
        conn.close()
        return rows

    # ---------------------- REFUND FUNCTION ----------------------

    def refund_sale(self, sale_id):
        """Process refund: restore stock and delete sale"""
        conn = self._connect()
        cursor = conn.cursor()
        
        try:
            # First, get all items from the sale
            cursor.execute("""
                SELECT medicine_id, batch_number, quantity 
                FROM sale_items 
                WHERE sale_id = ?
            """, (sale_id,))
            
            items = cursor.fetchall()
            
            # Restore stock for each item
            for item in items:
                medicine_id, batch, quantity = item
                cursor.execute("""
                    UPDATE medicines 
                    SET quantity = quantity + ? 
                    WHERE id = ? AND batch = ?
                """, (quantity, medicine_id, batch))
                
                if cursor.rowcount == 0:
                    raise Exception(f"Failed to restore stock for medicine ID {medicine_id}, batch {batch}")
            
            # Get sale details for confirmation message
            cursor.execute("SELECT invoice_number, net_amount FROM sales WHERE id = ?", (sale_id,))
            sale_info = cursor.fetchone()
            
            # Delete the sale (cascade will delete sale_items)
            cursor.execute("DELETE FROM sales WHERE id = ?", (sale_id,))
            
            conn.commit()
            
            return {
                'success': True,
                'invoice_number': sale_info[0],
                'refund_amount': sale_info[1]
            }
            
        except Exception as e:
            conn.rollback()
            raise e
            
        finally:
            conn.close()
        # database.py - Add these methods to the Database class after the existing methods

    def get_top_selling_medicines(self, limit=10, start_date=None, end_date=None):
        conn = self._connect()
        cursor = conn.cursor()
        
        query = """
            SELECT 
                m.name,
                m.batch,
                SUM(si.quantity) as total_sold,
                SUM(si.total_price) as total_revenue,
                m.quantity as current_stock
            FROM sale_items si
            JOIN medicines m ON si.medicine_id = m.id
            JOIN sales s ON si.sale_id = s.id
            WHERE 1=1
        """
        
        params = []
        if start_date and end_date:
            query += " AND DATE(s.sale_date) BETWEEN ? AND ?"
            params.extend([start_date, end_date])
        
        query += """
            GROUP BY si.medicine_id, si.batch_number
            ORDER BY total_sold DESC
            LIMIT ?
        """
        params.append(limit)
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return rows

    def get_expired_medicines(self):
        conn = self._connect()
        cursor = conn.cursor()
        today = datetime.now().strftime("%Y-%m-%d")
        cursor.execute("""
            SELECT * FROM medicines 
            WHERE expiry < ?
            ORDER BY expiry DESC
        """, (today,))
        rows = cursor.fetchall()
        conn.close()
        return rows

    def get_monthly_sales_summary(self):
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                strftime('%Y-%m', sale_date) as month,
                COUNT(*) as total_orders,
                SUM(net_amount) as total_revenue,
                AVG(net_amount) as avg_order_value
            FROM sales
            GROUP BY strftime('%Y-%m', sale_date)
            ORDER BY month DESC
            LIMIT 12
        """)
        rows = cursor.fetchall()
        conn.close()
        return rows

    def get_payment_method_summary(self, start_date=None, end_date=None):
        conn = self._connect()
        cursor = conn.cursor()
        
        query = """
            SELECT 
                payment_method,
                COUNT(*) as transaction_count,
                SUM(net_amount) as total_amount
            FROM sales
            WHERE 1=1
        """
        
        params = []
        if start_date and end_date:
            query += " AND DATE(sale_date) BETWEEN ? AND ?"
            params.extend([start_date, end_date])
        
        query += " GROUP BY payment_method ORDER BY total_amount DESC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        # Calculate percentages
        if rows:
            total_amount = sum(row[2] for row in rows)
            rows = [(row[0], row[1], row[2], (row[2]/total_amount*100) if total_amount > 0 else 0) for row in rows]
        
        conn.close()
        return rows

    def get_customer_summary(self, limit=10):
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                customer_name,
                COUNT(*) as purchase_count,
                SUM(net_amount) as total_spent,
                MAX(sale_date) as last_purchase
            FROM sales
            WHERE customer_name != 'Walk-in Customer'
            GROUP BY customer_name
            ORDER BY total_spent DESC
            LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        conn.close()
        return rows

    def get_daily_sales_trend(self, days=30):
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                DATE(sale_date) as sale_date,
                COUNT(*) as order_count,
                SUM(net_amount) as daily_revenue,
                SUM(CASE WHEN payment_method = 'Cash' THEN net_amount ELSE 0 END) as cash_sales,
                SUM(CASE WHEN payment_method = 'Card' THEN net_amount ELSE 0 END) as card_sales,
                SUM(CASE WHEN payment_method = 'UPI' THEN net_amount ELSE 0 END) as upi_sales
            FROM sales
            WHERE DATE(sale_date) >= DATE('now', '-' || ? || ' days')
            GROUP BY DATE(sale_date)
            ORDER BY sale_date
        """, (days,))
        rows = cursor.fetchall()
        conn.close()
        return rows

    def get_stock_summary(self):
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                COUNT(*) as total_medicines,
                SUM(quantity) as total_items,
                SUM(quantity * price) as total_stock_value,
                COUNT(CASE WHEN quantity = 0 THEN 1 END) as out_of_stock,
                COUNT(CASE WHEN quantity > 0 AND quantity < 10 THEN 1 END) as low_stock,
                COUNT(CASE WHEN expiry < DATE('now') THEN 1 END) as expired_count,
                COUNT(CASE WHEN expiry BETWEEN DATE('now') AND DATE('now', '+30 days') THEN 1 END) as expiring_soon
            FROM medicines
        """)
        row = cursor.fetchone()
        conn.close()
        return row\
    # backend/database.py - Add these missing methods to the Database class

    def get_all_sales(self):
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM sales 
            ORDER BY sale_date DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        return rows

    def get_todays_sales_with_items(self):
        today = datetime.now().strftime("%Y-%m-%d")
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                s.*,
                (SELECT COUNT(*) FROM sale_items WHERE sale_id = s.id) as item_count,
                (SELECT SUM(quantity) FROM sale_items WHERE sale_id = s.id) as total_items
            FROM sales s
            WHERE DATE(s.sale_date) = ?
            ORDER BY s.sale_date DESC
        """, (today,))
        rows = cursor.fetchall()
        conn.close()
        return rows

    def get_best_selling_today(self):
        today = datetime.now().strftime("%Y-%m-%d")
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                si.medicine_name,
                SUM(si.quantity) as total_sold
            FROM sale_items si
            JOIN sales s ON si.sale_id = s.id
            WHERE DATE(s.sale_date) = ?
            GROUP BY si.medicine_name
            ORDER BY total_sold DESC
            LIMIT 1
        """, (today,))
        row = cursor.fetchone()
        conn.close()
        return row[0] if row else "N/A"

    def get_payment_summary_today(self):
        today = datetime.now().strftime("%Y-%m-%d")
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                payment_method,
                COUNT(*) as count,
                SUM(net_amount) as amount
            FROM sales
            WHERE DATE(sale_date) = ?
            GROUP BY payment_method
        """, (today,))
        rows = cursor.fetchall()
        conn.close()
        
        # Format as string
        if not rows:
            return "Cash: 0, Card: 0, UPI: 0"
        
        summary = []
        for method, count, amount in rows:
            summary.append(f"{method}: {count}")
        return ", ".join(summary)