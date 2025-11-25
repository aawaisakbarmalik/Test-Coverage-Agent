from dataclasses import dataclass, field
from typing import List

@dataclass
class Item:
    name: str
    price: float
    qty: int = 1

@dataclass
class Order:
    items: List[Item] = field(default_factory=list)
    coupon: str | None = None

    def add_item(self, name: str, price: float, qty: int = 1):
        if qty <= 0:
            raise ValueError("qty must be > 0")
        self.items.append(Item(name, price, qty))

    def subtotal(self) -> float:
        return sum(i.price * i.qty for i in self.items)

    def discount_rate(self) -> float:
        if self.coupon == "SAVE10":
            return 0.10
        if self.coupon == "SAVE20":
            return 0.20
        return 0.0

    def total(self, tax_rate: float = 0.0) -> float:
        sub = self.subtotal()
        sub -= sub * self.discount_rate()
        tax = sub * tax_rate if tax_rate > 0 else 0.0
        return round(sub + tax, 2)

    def apply_coupon(self, code: str):
        self.coupon = code
