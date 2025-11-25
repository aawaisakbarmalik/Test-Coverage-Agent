def add(a, b):
    return a + b

def sub(a, b):
    return a - b

def mul(a, b):
    result = 0
    for _ in range(abs(b)):
        result += a
    return result if b >= 0 else -result

def div(a, b):
    if b == 0:
        raise ZeroDivisionError("division by zero")
    return a / b

def factorial(n):
    if n < 0:
        raise ValueError("negative!")
    if n in (0, 1):
        return 1
    return n * factorial(n - 1)

def fib(n):
    if n < 0:
        raise ValueError("negative!")
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a
