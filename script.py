class BankAccount:
    def __init__(self, initial_balance=0):
        self.balance = initial_balance

    def deposit(self, amount):
        if amount > 0:
            self.balance += amount
        else:
            raise ValueError("Deposit amount must be positive")

    def withdraw(self, amount):
        self.balance -= amount

import unittest

class TestBankAccount(unittest.TestCase):
    def test_withdraw_more_than_balance(self):
        account = BankAccount(100)
        with self.assertRaises(ValueError):
            account.withdraw(200)

if __name__ == "__main__":
    unittest.main()