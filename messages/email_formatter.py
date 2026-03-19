"""
將商品 dict 列表格式化為 Email HTML 字串。
"""


def _format_price(price_val) -> str:
    """安全地將價格值格式化為貨幣字串。"""
    try:
        return f"${int(float(price_val)):,}"
    except (ValueError, TypeError):
        return "$0"


def format_email_message(products_info: list) -> str:
    """將商品 dict 列表格式化為 HTML Email 內容。"""
    html_content = "<ul>"
    for product in products_info:
        formatted_price = _format_price(product.get("price"))
        product_id = product.get("id", "")
        product_link = f"https://www.momoshop.com.tw/goods/GoodsDetail.jsp?i_code={product_id}"
        html_content += f"""
            <img src="{product.get('image_url', '')}" alt="product image" width="100"><br>
            <strong>品牌名稱:</strong> {product.get('brand', 'Unknown')}<br>
            <strong>商品名稱:</strong> {product.get('product_name', 'Unknown')}<br>
            <strong>價格:</strong> {formatted_price}<br>
            <strong>購買連結:</strong> <a href="{product_link}">{product_link}</a><br><br>
        """
    html_content += "</ul>"
    return html_content