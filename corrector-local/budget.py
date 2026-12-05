"""Optional local reservation ceiling. Not a guarantee of provider billing."""
import math
from decimal import Decimal,InvalidOperation
def install(store):
    store.c.executescript("""CREATE TABLE IF NOT EXISTS budget_settings(id INTEGER PRIMARY KEY CHECK(id=1),cap INTEGER NOT NULL,reserve INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS budget_attempts(id INTEGER PRIMARY KEY,vid INTEGER NOT NULL,reserved INTEGER NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);""")
def cents(value):
    try:
        n=Decimal(str(value).replace(',','.'))
        if not n.is_finite() or not 0<n<=100000 or n!=n.quantize(Decimal('.01')):raise ValueError()
        return int(n*100)
    except (InvalidOperation,ValueError,TypeError):raise ValueError('Introduce un importe positivo, hasta dos decimales.')
def settings(store):
    row=store.c.execute('SELECT cap,reserve FROM budget_settings WHERE id=1').fetchone()
    used=store.c.execute('SELECT COALESCE(SUM(reserved),0) FROM budget_attempts').fetchone()[0]
    return (row[0],row[1],used) if row else (None,None,used)
def configure(store,cap,reserve):
    cap,reserve=cents(cap),cents(reserve)
    if reserve>cap:raise ValueError('La reserva por consulta supera el límite.')
    with store.c:store.c.execute('INSERT INTO budget_settings VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET cap=excluded.cap,reserve=excluded.reserve',(cap,reserve))
def disable(store):
    with store.c:store.c.execute('DELETE FROM budget_settings WHERE id=1')
def before_request(store,vid):
    with store.c:
        store.c.execute('BEGIN IMMEDIATE')
        cap,reserve,used=settings(store)
        if cap is None:return
        if used+reserve>cap:raise ValueError('Límite local de reservas alcanzado. Revisa consumo y presupuesto.')
        store.c.execute('INSERT INTO budget_attempts(vid,reserved) VALUES(?,?)',(vid,reserve))
