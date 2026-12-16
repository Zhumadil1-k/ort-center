"""
Эксперимент: два подключения изменяют одни и те же данные при разных уровнях изоляции.
Запуск: python isolation_experiment.py [port] [password]
Результат печатается и сохраняется в ../results/isolation_experiment.txt
"""
import sys
from pathlib import Path

import psycopg2
from psycopg2 import errors

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5432
PWD = sys.argv[2] if len(sys.argv) > 2 else "postgres"
out = []


def log(s=""):
    print(s)
    out.append(s)


def connect():
    c = psycopg2.connect(host="localhost", port=PORT, dbname="ort_center", user="postgres", password=PWD)
    c.autocommit = False
    return c


def price(cur):
    cur.execute("SELECT price FROM courses WHERE course_id = 1")
    return cur.fetchone()[0]


a, b = connect(), connect()
ca, cb = a.cursor(), b.cursor()
cb.execute("SELECT price FROM courses WHERE course_id = 1")
start_price = cb.fetchone()[0]
b.commit()

for level in ("READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"):
    log(f"=== {level} ===")
    ca.execute(f"BEGIN ISOLATION LEVEL {level}")
    p1 = price(ca)
    log(f"T1: читает цену курса 1 = {p1}")
    cb.execute("UPDATE courses SET price = price + 500 WHERE course_id = 1")
    b.commit()
    log("T2: UPDATE price = price + 500; COMMIT")
    p2 = price(ca)
    log(f"T1: повторное чтение = {p2} -> " + ("неповторяющееся чтение (видит чужой COMMIT)"
                                              if p2 != p1 else "снимок не изменился"))
    try:
        ca.execute("UPDATE courses SET price = price + 1 WHERE course_id = 1")
        a.commit()
        log("T1: UPDATE той же строки -> COMMIT успешен (lost update не возникает: T1 применяет +1 к новой версии)")
    except errors.SerializationFailure as e:
        a.rollback()
        log(f"T1: UPDATE той же строки -> ОШИБКА: {e.pgerror.strip().splitlines()[0]}")
    log()

# write skew при SERIALIZABLE / REPEATABLE READ
log("=== Write skew: две транзакции одновременно проверяют число активных учеников и снимают по одному ===")
cb.execute("""SELECT group_id FROM enrollments WHERE status='active' GROUP BY group_id
              HAVING COUNT(*) >= 2 ORDER BY group_id LIMIT 1""")
gid = cb.fetchone()[0]
cb.execute("SELECT enrollment_id FROM enrollments WHERE group_id=%s AND status='active' ORDER BY 1 LIMIT 2", (gid,))
e1, e2 = [r[0] for r in cb.fetchall()]
b.commit()
for level in ("REPEATABLE READ", "SERIALIZABLE"):
    ca.execute(f"BEGIN ISOLATION LEVEL {level}")
    cb.execute(f"BEGIN ISOLATION LEVEL {level}")
    q = "SELECT COUNT(*) FROM enrollments WHERE group_id=%s AND status='active'"
    ca.execute(q, (gid,)); n1 = ca.fetchone()[0]
    cb.execute(q, (gid,)); n2 = cb.fetchone()[0]
    ca.execute("UPDATE enrollments SET status='dropped' WHERE enrollment_id=%s", (e1,))
    cb.execute("UPDATE enrollments SET status='dropped' WHERE enrollment_id=%s", (e2,))
    a.commit()
    try:
        b.commit()
        res = "оба COMMIT прошли -> аномалия write skew допущена"
    except errors.SerializationFailure as e:
        b.rollback()
        res = "T2: " + e.pgerror.strip().splitlines()[0] + " -> аномалия предотвращена"
    log(f"{level}: T1 и T2 видят {n1}/{n2} активных, каждый снимает по одному; {res}")
    # вернуть данные
    cb.execute("UPDATE enrollments SET status='active' WHERE enrollment_id IN (%s,%s)", (e1, e2))
    b.commit()

# вернуть цену
cb.execute("UPDATE courses SET price = %s WHERE course_id = 1", (start_price,))
b.commit()
a.close(); b.close()
Path(__file__).resolve().parent.parent.joinpath("results", "isolation_experiment.txt").write_text(
    "\n".join(out), encoding="utf-8")
