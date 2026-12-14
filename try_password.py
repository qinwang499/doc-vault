"""试密码哈希：看清 $2b$ 和盐"""

from passlib.context import CryptContext

ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

password = "mypass123"

h1 = ctx.hash(password)
h2 = ctx.hash(password)

print("第一个哈希:", h1)
print("第二个哈希:", h2)
print("两个一样吗:", h1 == h2)
print("跟明文一样吗:", h1 == password)
print("长度:", len(h1))
print()

print("用第一个哈希验证正确密码:", ctx.verify(password, h1))
print("用第一个哈希验证错误密码:", ctx.verify("wrong", h1))
print("用第二个哈希验证正确密码:", ctx.verify(password, h2))