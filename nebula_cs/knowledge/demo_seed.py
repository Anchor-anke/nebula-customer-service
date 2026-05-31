from __future__ import annotations

import json
import sqlite3
from pathlib import Path


def ensure_demo_dataset(demo_dir: Path) -> None:
    """写入 DATASET.md 要求的虚构数据（可重复调用，覆盖固定文件名）。"""
    demo_dir = Path(demo_dir)
    (demo_dir / "docs").mkdir(parents=True, exist_ok=True)
    (demo_dir / "site").mkdir(parents=True, exist_ok=True)

    (demo_dir / "docs" / "return_policy.md").write_text(
        """# 星云市集退换货政策（虚构）

- 自签收日起 **7 天内**可申请无理由退货（商品完好、附件齐全）。
- 数码类激活后不支持无理由退货，质量问题可走售后检测。
- 运费：非质量问题退货由买家承担寄回运费。
""",
        encoding="utf-8",
    )
    (demo_dir / "docs" / "shipping.md").write_text(
        """# 配送说明（虚构）

- 现货订单一般 48 小时内发货。
- 偏远地区可能增加 1～3 天运输时间。
""",
        encoding="utf-8",
    )
    (demo_dir / "docs" / "warranty.md").write_text(
        """# 保修条款（虚构）

- 小家电自签收起 12 个月保修（非人为损坏）。
- 需保留购买凭证与 SN 码照片。
""",
        encoding="utf-8",
    )

    products_rows: list[tuple[str, str, float, int, str, str]] = []
    categories = ["家居", "数码配件", "食品零食", "运动"]
    for i in range(1, 23):
        sku = f"SKU-XY-{i:03d}"
        name = f"星云示例商品{i:03d}号"
        price = 19.9 + (i % 7) * 10.5
        stock = (i * 3) % 200
        cat = categories[i % len(categories)]
        desc = f"这是完全虚构的商品描述{i}，用于检索演示。"
        products_rows.append((sku, name, round(price, 2), stock, cat, desc))

    html_items = "".join(
        f"<li>{name} — {sku} — 约 {price} 元</li>"
        for sku, name, price, _, _, _ in products_rows[:12]
    )
    products_html = (
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
        "<title>星云市集（虚构）商品列表</title>"
        f"<body><h1>星云市集 示例列表页</h1><ul>{html_items}</ul>"
        "<p>本页为 Demo 静态官网摘要，用于关键词检索。</p>"
        "</body></html>"
    )
    (demo_dir / "site" / "products.html").write_text(products_html, encoding="utf-8")

    tickets_path = demo_dir / "tickets.jsonl"
    tickets: list[dict[str, object]] = []
    for i in range(1, 18):
        tickets.append(
            {
                "id": f"T-{i:04d}",
                "title": f"示例工单：App 绑定失败 #{i}",
                "summary": "用户反馈无法绑定手机号，重置缓存后恢复。建议引导检查短信权限。",
                "status": "closed",
            }
        )
    tickets.append(
        {
            "id": "T-9012",
            "title": "退换周期咨询",
            "summary": "用户询问几天内可退，按政策答复 7 天内无理由（商品完好）。",
            "status": "closed",
        }
    )
    ticket_lines = "\n".join(json.dumps(t, ensure_ascii=False) for t in tickets)
    tickets_path.write_text(ticket_lines, encoding="utf-8")

    db_path = demo_dir / "catalog.sqlite"
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """CREATE TABLE products (
                sku TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                price_yuan REAL NOT NULL,
                stock INTEGER NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL
            )"""
        )
        conn.executemany(
            "INSERT INTO products VALUES (?,?,?,?,?,?)",
            products_rows,
        )
        conn.commit()
    finally:
        conn.close()
