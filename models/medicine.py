class Medicine:

    def __init__(self, name, batch, quantity, price, expiry, med_id=None):
        # Convert all values to proper types
        try:
            self.id = int(med_id) if med_id is not None else 0
        except (ValueError, TypeError):
            self.id = 0
            
        self.name = str(name) if name is not None else ""
        self.batch = str(batch) if batch is not None else ""
        
        # Convert quantity to integer
        try:
            if isinstance(quantity, str):
                # Remove any non-numeric characters
                quantity_str = ''.join(filter(str.isdigit, quantity))
                self.quantity = int(quantity_str) if quantity_str else 0
            else:
                self.quantity = int(quantity) if quantity is not None else 0
        except (ValueError, TypeError):
            self.quantity = 0
        
        # Convert price to float
        try:
            if isinstance(price, str):
                # Extract numeric value from string
                import re
                price_match = re.search(r'[\d.]+', price)
                if price_match:
                    self.price = float(price_match.group())
                else:
                    self.price = 0.0
            else:
                self.price = float(price) if price is not None else 0.0
        except (ValueError, TypeError):
            self.price = 0.0
        
        self.expiry = str(expiry) if expiry is not None else ""

    def __str__(self):
        return f"{self.name} (Batch: {self.batch}, Qty: {self.quantity}, Price: Rs.{self.price:.2f})"

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'batch': self.batch,
            'quantity': self.quantity,
            'price': self.price,
            'expiry': self.expiry
        }