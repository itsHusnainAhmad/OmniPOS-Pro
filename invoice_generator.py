# invoice_generator.py
import os
import datetime
from jinja2 import Environment, FileSystemLoader

def generate_invoice(sale_data, sale_items, customer_data, shop_settings, cashier_name="Admin"):
    """
    Generates a thermal receipt PDF using a Jinja2 HTML template.
    """
    try:
        # --- MODIFIED: Read new tax amounts ---
        subtotal = sale_data.get('subtotal', 0.0)
        total_discount = sale_data.get('discount_amount', 0.0)
        pra_tax_amount = sale_data.get('pra_tax_amount', 0.0)
        sales_tax_amount = sale_data.get('sales_tax_amount', 0.0)

        taxable_base = subtotal - total_discount
        
        # --- MODIFIED: Calculate percentages for both taxes ---
        total_discount_percent = (total_discount / subtotal) * 100 if subtotal > 0 else 0
        total_pra_tax_percent = (pra_tax_amount / taxable_base) * 100 if taxable_base > 0 else 0
        total_sales_tax_percent = (sales_tax_amount / taxable_base) * 100 if taxable_base > 0 else 0
        
        context = {
            'shop_name': shop_settings.get('shop_name', 'OmniPOS Pro'),
            'shop_ntn': shop_settings.get('shop_ntn', 'Your NTN Here'),
            'receipt_title': "SERVICE RECEIPT",
            'invoice_number': f"SRV-{sale_data['id']}",
            'date': datetime.datetime.now().strftime('%d-%b-%Y'),
            'time': datetime.datetime.now().strftime('%I:%M %p'),
            'client_name': customer_data.get('name', 'Walk-in Customer'),
            'client_phone': customer_data.get('phone', 'N/A'),
            'cashier_name': cashier_name,
            'payment_method': sale_data.get('payment_method', 'Cash'),
            
            'subtotal': f"{subtotal:.2f}",
            'total_discount': f"{total_discount:.2f}",
            
            # --- MODIFIED: Pass new tax values to template ---
            'total_pra_tax': f"{pra_tax_amount:.2f}",
            'total_sales_tax': f"{sales_tax_amount:.2f}",
            
            'shipping': "0.00", # Keep 0
            'grand_total': f"{sale_data['final_amount']:.2f}",
            'amount_paid': f"{sale_data['amount_paid']:.2f}",
            'balance_due': f"{sale_data['balance_due']:.2f}",
            
            # --- MODIFIED: Pass new tax percentages to template ---
            'total_discount_percent': f"{total_discount_percent:.1f}",
            'total_pra_tax_percent': f"{total_pra_tax_percent:.1f}",
            'total_sales_tax_percent': f"{total_sales_tax_percent:.1f}",
            
            'thank_you_message': shop_settings.get('receipt_thank_you', 'THANK YOU FOR VISITING OMNIPOS PRO!'),
            'policy_title': shop_settings.get('receipt_policy_title', 'CANCELLATION & REFUND POLICY'),
            'policy_line_1': shop_settings.get('receipt_policy_1', 'Reschedule allowed 24 hours prior.'),
            'policy_line_2': shop_settings.get('receipt_policy_2', 'Advance non-refundable, adjustable next visit.'),
            'shop_whatsapp': shop_settings.get('shop_whatsapp', '+92 XXX XXXXXXX'),
            'shop_web_email': shop_settings.get('shop_web_email', 'yourweb@example.com'),

            'items': []
        }

        for item in sale_items:
            name_parts = item['name'].split('-', 1)
            name = name_parts[0].strip()
            color = name_parts[1].strip() if len(name_parts) > 1 else '' # 'color' is not used, but good to keep
            
            price_per_item = item.get('price_per_suit', 0.0) 
            
            # --- MODIFIED: Create display strings for all 3 (discount, pra, sales) ---
            if item['final_item_discount'] > 0:
                discount_display = f"{item['effective_discount_percent']:.1f}% (-Rs. {item['final_item_discount']:.2f})"
            else:
                discount_display = "- Rs. 0.00"
            
            if item['final_item_pra_tax'] > 0:
                pra_tax_display = f"{item['effective_pra_tax_percent']:.1f}% (+Rs. {item['final_item_pra_tax']:.2f})"
            else:
                pra_tax_display = "+ Rs. 0.00"
                
            if item['final_item_sales_tax'] > 0:
                sales_tax_display = f"{item['effective_sales_tax_percent']:.1f}% (+Rs. {item['final_item_sales_tax']:.2f})"
            else:
                sales_tax_display = "+ Rs. 0.00"

            item_dict = {
                'name': item['name'],
                'sku': item['sku'],
                'quantity_display': f"{item['qty']}",
                'price_per_item': f"{price_per_item:.2f}",
                'total_price': f"{item['item_total_price']:.2f}",
                'discount_str': discount_display,
                'pra_tax_str': pra_tax_display,     # New
                'sales_tax_str': sales_tax_display, # New
            }
            context['items'].append(item_dict)
            
        env = Environment(loader=FileSystemLoader('.'))
        template = env.get_template('thermal_receipt_template.html')
        final_html = template.render(context)
        

        invoice_dir = 'invoices'
        if not os.path.exists(invoice_dir):
            os.makedirs(invoice_dir)
        
        invoice_path = os.path.join(invoice_dir, f"RECEIPT_SRV-{sale_data['id']}.pdf")
        
        # Import WeasyPrint lazily so the module can be imported even when
        # system dependencies (libcairo, pango, harfbuzz) are missing or
        # fail to load during application startup.
        try:
            from weasyprint import HTML
        except Exception as imp_err:
            # If WeasyPrint (or its native deps) can't be imported, save
            # the rendered HTML as a fallback so the app doesn't crash on
            # import and the invoice can still be inspected / printed.
            html_path = os.path.join(invoice_dir, f"RECEIPT_SRV-{sale_data['id']}.html")
            with open(html_path, 'w', encoding='utf-8') as fh:
                fh.write(final_html)
            print(
                "WeasyPrint not available; saved invoice as HTML:", html_path,
                "(install WeasyPrint and its system dependencies for PDF output)"
            )
            return html_path

        html_doc = HTML(string=final_html, base_url='.')
        html_doc.write_pdf(invoice_path)
        
        print(f"Successfully generated service receipt: {invoice_path}")
        return invoice_path

    except Exception as e:
        print(f"An error occurred during receipt generation: {e}")
        return None