def fibonacci(n, a=0, b=1, res=None):
    if res is None:
        res = []
    if n == 0:
        return res
    res.append(a)
    return fibonacci(n - 1, b, a + b, res)


fib_list = fibonacci(10)
print(fib_list)