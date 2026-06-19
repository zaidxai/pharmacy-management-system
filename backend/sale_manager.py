# backend/sale_manager.py
import sqlite3
from datetime import datetime
import random
import string
from backend.database import Database
class SaleManager:
    
    def __init__(self, db_name="pharmacy.db"):
        self.db_name = db_name
        self.db = Database(db_name)
        self.current_sale_items = []
        
    def generate_invoice_number(self):
        date_part = datetime.now().strftime("%Y%m%d")
        random_part = ''.join(random.choices(string.digits, k=4))
        return f"INV-{date_part}-{random_part}"
    
    def search_medicine(self, name):
        return self.db.search_medicine_by_name(name)
    
    def get_medicine_details(self, medicine_id, batch=None):
        if batch:
            return self.db.get_medicine_by_batch(medicine_id, batch)
        return self.db.get_medicine_by_id(medicine_id)
    
    def add_to_cart(self, medicine_id, medicine_name, batch, quantity, unit_price):
        # Check if medicine already in cart
        for item in self.current_sale_items:
            if item['medicine_id'] == medicine_id and item['batch_number'] == batch:
                # Update existing item
                item['quantity'] += quantity
                item['total_price'] = item['quantity'] * item['unit_price']
                return True
        
        # Add new item to cart
        item = {
            'medicine_id': medicine_id,
            'medicine_name': medicine_name,
            'batch_number': batch,
            'quantity': quantity,
            'unit_price': unit_price,
            'total_price': quantity * unit_price
        }
        self.current_sale_items.append(item)
        return True
    
    def remove_from_cart(self, index):
        if 0 <= index < len(self.current_sale_items):
            self.current_sale_items.pop(index)
            return True
        return False
    
    def update_cart_item_quantity(self, index, new_quantity):
        if 0 <= index < len(self.current_sale_items):
            if new_quantity > 0:
                self.current_sale_items[index]['quantity'] = new_quantity
                self.current_sale_items[index]['total_price'] = new_quantity * self.current_sale_items[index]['unit_price']
                return True
        return False
    
    def clear_cart(self):
        self.current_sale_items = []
    
    def get_cart_total(self):
        return sum(item['total_price'] for item in self.current_sale_items)
    
    def get_cart_summary(self):
        total_amount = self.get_cart_total()
        total_items = len(self.current_sale_items)
        total_quantity = sum(item['quantity'] for item in self.current_sale_items)
        
        return {
            'total_items': total_items,
            'total_quantity': total_quantity,
            'total_amount': total_amount,
            'items': self.current_sale_items
        }
    
    def process_sale(self, customer_info=None, discount=0, payment_method='Cash'):
        if not self.current_sale_items:
            raise ValueError("Cart is empty. Add items before processing sale.")
        
        # Check stock availability - FIXED TYPE COMPARISON
        for item in self.current_sale_items:
            medicine = self.db.get_medicine_by_batch(item['medicine_id'], item['batch_number'])
            if not medicine:
                raise ValueError(f"Medicine {item['medicine_name']} (Batch: {item['batch_number']}) not found")
            
            # FIX: Ensure both values are integers before comparison
            try:
                current_stock = int(medicine[3])  # Convert to int
                requested_quantity = int(item['quantity'])  # Ensure it's int
            except (ValueError, TypeError) as e:
                raise ValueError(f"Invalid quantity type for {item['medicine_name']}: {e}")
            
            if current_stock < requested_quantity:
                raise ValueError(f"Insufficient stock for {item['medicine_name']}. Available: {current_stock}, Requested: {requested_quantity}")
        
        # Calculate totals
        total_amount = self.get_cart_total()
        net_amount = total_amount - discount
        
        # Prepare sale data
        sale_data = {
            'invoice_number': self.generate_invoice_number(),
            'customer_name': customer_info.get('name', 'Walk-in Customer') if customer_info else 'Walk-in Customer',
            'total_amount': total_amount,
            'discount': discount,
            'net_amount': net_amount,
            'payment_method': payment_method,
            'sale_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        # Create sale in database
        try:
            sale_id = self.db.create_sale(sale_data, self.current_sale_items)
            
            # Clear cart after successful sale
            self.clear_cart()
            
            return {
                'sale_id': sale_id,
                'invoice_number': sale_data['invoice_number'],
                'customer_name': sale_data['customer_name'],
                'total_amount': total_amount,
                'discount': discount,
                'net_amount': net_amount,
                'payment_method': payment_method
            }
            
        except Exception as e:
            raise e
    
    def get_todays_sales(self):
        today = datetime.now().strftime("%Y-%m-%d")
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM sales 
            WHERE DATE(sale_date) = ?
            ORDER BY sale_date DESC
        ''', (today,))
        rows = cursor.fetchall()
        conn.close()
        return rows
    
    def get_sales_by_date_range(self, start_date, end_date):
        return self.db.get_sales_by_date_range(start_date, end_date)
    
    def get_daily_summary(self, date=None):
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        return self.db.get_daily_sales(date)
    
    def get_sale_details(self, sale_id):
        return self.db.get_sale_details(sale_id)
    
    def get_all_sales(self):
        return self.db.get_all_sales()
    
    # Stock management
    def check_stock_availability(self, medicine_id, batch, requested_quantity):
        medicine = self.db.get_medicine_by_batch(medicine_id, batch)
        if medicine:
            # FIX: Convert to int
            try:
                current_stock = int(medicine[3])
                return current_stock >= int(requested_quantity)
            except (ValueError, TypeError):
                return False
        return False
    
    def get_low_stock_medicines(self, threshold=10):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM medicines 
            WHERE quantity <= ?
            ORDER BY quantity ASC
        ''', (threshold,))
        rows = cursor.fetchall()
        conn.close()
        return rows
    
    def get_sales_by_medicine(self, medicine_id, start_date=None, end_date=None):
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        
        query = '''
            SELECT 
                DATE(s.sale_date) as sale_date,
                SUM(si.quantity) as total_quantity_sold,
                SUM(si.total_price) as total_revenue
            FROM sale_items si
            JOIN sales s ON si.sale_id = s.id
            WHERE si.medicine_id = ?
        '''
        
        params = [medicine_id]
        
        if start_date and end_date:
            query += ' AND DATE(s.sale_date) BETWEEN ? AND ?'
            params.extend([start_date, end_date])
        
        query += ' GROUP BY DATE(s.sale_date) ORDER BY sale_date DESC'
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return rows

    # ---------------------- REFUND FUNCTION ----------------------

    def refund_sale(self, sale_id):
        return self.db.refund_sale(sale_id)
    # sale_manager.py - Add these methods at the end of the SaleManager class

    def get_top_selling_medicines(self, limit=10, start_date=None, end_date=None):
        return self.db.get_top_selling_medicines(limit, start_date, end_date)

    def get_payment_method_summary(self, start_date=None, end_date=None):
        return self.db.get_payment_method_summary(start_date, end_date)

    def get_monthly_sales_summary(self):
        return self.db.get_monthly_sales_summary()

    def get_customer_summary(self, limit=10):
        return self.db.get_customer_summary(limit)

    def get_daily_sales_trend(self, days=30):
        return self.db.get_daily_sales_trend(days)
    # backend/sale_manager.py - Update the get_todays_sales method

    def get_todays_sales(self):
        today = datetime.now().strftime("%Y-%m-%d")
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT 
                s.*,
                (SELECT COUNT(*) FROM sale_items WHERE sale_id = s.id) as item_count,
                (SELECT SUM(quantity) FROM sale_items WHERE sale_id = s.id) as total_items
            FROM sales s
            WHERE DATE(s.sale_date) = ?
            ORDER BY s.sale_date DESC
        ''', (today,))
        rows = cursor.fetchall()
        conn.close()
        return rows