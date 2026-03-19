"""
將商品 dict 列表格式化為 Telegram HTML 訊息字串列表。
"""


def _format_price(price_val) -> str:
    """安全地將價格值格式化為貨幣字串。"""
    try:
        return f"${int(float(price_val)):,}"
    except (ValueError, TypeError):
        return "$0"


def format_telegram_message(
    products_info: list,
    max_message_length: int = 4096,
    batch_size: int = 100,
) -> list[str]:
    """
    將商品 dict 列表格式化為 Telegram HTML 訊息字串列表。
    自動依 Telegram 的長度限制切割為多則訊息。
    """
    messages = []

    for i in range(0, len(products_info), batch_size):
        batch = products_info[i : i + batch_size]
        message = ""

        for product in batch:
            formatted_price = _format_price(product.get("price"))
            product_id = product.get("id", "")
            product_link = f"https://www.momoshop.com.tw/goods/GoodsDetail.jsp?i_code={product_id}"
            product_message = (
                f"✨ <b>{product.get('brand', 'Unknown')}</b> - {product.get('product_name', 'Unknown')}\n"
                f"💰 價格: {formatted_price}\n"
                f'🔗 <b>購買連結:</b> <a href="{product_link}">{product_link}</a>\n\n'
            )

            if len(message) + len(product_message) > max_message_length:
                split_index = message[:max_message_length].rfind("\n\n")
                if split_index == -1:
                    split_index = max_message_length
                messages.append(message[:split_index])
                message = message[split_index:]

            message += product_message

        if message:
            messages.append(message)

    return messages