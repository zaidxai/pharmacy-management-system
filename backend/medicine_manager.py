# backend/medicine_manager.py
from models.medicine import Medicine
from backend.database import Database
from datetime import datetime, timedelta

class MedicineManager:

    LOW_STOCK_THRESHOLD = 10  # define low stock

    def __init__(self):
        self.db = Database()

    def add_medicine(self, name, batch, quantity, price, expiry):
        self.db.insert_medicine(name, batch, quantity, price, expiry)

    def get_all_medicines(self):
        rows = self.db.fetch_all_medicines()
        medicines = []
        for row in rows:
            med_id, name, batch, quantity, price, expiry = row
            medicines.append(Medicine(name, batch, quantity, price, expiry, med_id))
        return medicines

    def get_low_stock_medicines(self):
        low_stock = []
        for med in self.get_all_medicines():
            if int(med.quantity) < self.LOW_STOCK_THRESHOLD:
                low_stock.append(med)
        return low_stock

    def get_near_expiry_medicines(self, days=30):
        near_expiry = []
        today = datetime.today()
        limit_date = today + timedelta(days=days)
        for med in self.get_all_medicines():
            expiry_date = datetime.strptime(med.expiry, "%Y-%m-%d")
            if today <= expiry_date <= limit_date:
                near_expiry.append(med)
        return near_expiry
    # medicine_manager.py - Add this method to MedicineManager class

    def get_all_medicines(self, force_refresh=True):
        rows = self.db.fetch_all_medicines()
        medicines = []
        for row in rows:
            med_id, name, batch, quantity, price, expiry = row
            medicines.append(Medicine(name, batch, quantity, price, expiry, med_id))
        return medicines 
