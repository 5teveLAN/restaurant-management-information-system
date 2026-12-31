import { useCallback, useEffect, useState } from 'react';
import { createOrder, fetchMenu, fetchTables, type MenuItem, type Table } from './api.ts';

interface Draft {
  quantity: number;
  note: string;
}

/** E13 建立訂單：選桌號 → 加入餐點 → 確認送出 → 列印點單 */
export default function OrderPage({ employeeId }: { employeeId: string }) {
  const [tables, setTables] = useState<Table[]>([]);
  const [tableNumber, setTableNumber] = useState('');
  const [menu, setMenu] = useState<MenuItem[]>([]);
  const [cart, setCart] = useState<Record<string, Draft>>({});
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [slip, setSlip] = useState('');
  const [message, setMessage] = useState('');

  const loadTables = useCallback(() => {
    fetchTables(employeeId)
      .then(setTables)
      .catch((err: Error) => setMessage(err.message));
  }, [employeeId]);

  useEffect(loadTables, [loadTables]);

  function reset() {
    setTableNumber('');
    setMenu([]);
    setCart({});
    setConfirming(false);
  }

  async function chooseTable(number: string) {
    reset();
    setSlip('');
    setMessage('');
    try {
      setMenu(await fetchMenu(employeeId, number));
      setTableNumber(number);
    } catch (err) {
      setMessage((err as Error).message);
    }
  }

  function setLine(id: string, change: Partial<Draft>) {
    setConfirming(false);
    setCart((old) => ({ ...old, [id]: { ...(old[id] ?? { quantity: 0, note: '' }), ...change } }));
  }

  const chosen = menu.filter((item) => (cart[item.menuItemId]?.quantity ?? 0) > 0);
  const total = chosen.reduce((sum, item) => sum + Math.round(Number(item.price) * 100) * cart[item.menuItemId].quantity, 0) / 100;

  async function submit() {
    setBusy(true);
    setMessage('');
    try {
      const result = await createOrder(
        employeeId,
        tableNumber,
        chosen.map((item) => ({ menuItemId: item.menuItemId, ...cart[item.menuItemId] })),
      );
      reset();
      setSlip(result.slip);
      setMessage(
        result.printed
          ? `訂單建立成功，訂單編號 ${result.order.orderId}`
          : `訂單 ${result.order.orderId} 已建立，但點單列印失敗`,
      );
      loadTables();
    } catch (err) {
      setMessage((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <h2>建立訂單</h2>
      <p>
        桌號：
        {tables.map((t) => (
          <button key={t.tableNumber} onClick={() => chooseTable(t.tableNumber)} disabled={busy}>
            {t.tableNumber}（{t.status === 'OCCUPIED' ? '入座' : '空桌'}）
          </button>
        ))}
      </p>
      {message && <p role="status">{message}</p>}

      {tableNumber && (
        <>
          <h3>{tableNumber} 桌菜單</h3>
          <table cellPadding={6}>
            <thead>
              <tr>
                <th>餐點</th>
                <th>單價</th>
                <th>數量</th>
                <th>客製需求</th>
              </tr>
            </thead>
            <tbody>
              {menu.map((item) => (
                <tr key={item.menuItemId}>
                  <td>{item.name}</td>
                  <td>{Number(item.price)}</td>
                  <td>
                    <input
                      type="number"
                      min={0}
                      step={1}
                      aria-label={`${item.name} 數量`}
                      value={cart[item.menuItemId]?.quantity ?? 0}
                      onChange={(e) => setLine(item.menuItemId, { quantity: Math.max(0, Math.trunc(Number(e.target.value))) })}
                    />
                  </td>
                  <td>
                    <input
                      aria-label={`${item.name} 客製需求`}
                      value={cart[item.menuItemId]?.note ?? ''}
                      onChange={(e) => setLine(item.menuItemId, { note: e.target.value })}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p>小計：{total}</p>
          {!confirming ? (
            <button onClick={() => setConfirming(true)} disabled={chosen.length === 0}>
              確認送出
            </button>
          ) : (
            <div>
              <h3>訂單摘要</h3>
              <ul>
                {chosen.map((item) => (
                  <li key={item.menuItemId}>
                    {item.name} x{cart[item.menuItemId].quantity} {cart[item.menuItemId].note}
                  </li>
                ))}
              </ul>
              <p>總金額：{total}</p>
              <button onClick={submit} disabled={busy}>
                確認訂單
              </button>
              <button onClick={() => setConfirming(false)} disabled={busy}>
                返回修改
              </button>
            </div>
          )}
          <button onClick={reset} disabled={busy}>
            取消本次點餐
          </button>
        </>
      )}

      {slip && (
        <>
          <pre className="printable">{slip}</pre>
          <button onClick={() => window.print()}>列印點單</button>
        </>
      )}
    </section>
  );
}
