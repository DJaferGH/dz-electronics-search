import streamlit as st
import urllib.parse
import requests
from bs4 import BeautifulSoup
import time
import urllib3

# إخفاء تحذيرات شهادات الأمان (SSL) المزعجة للمواقع المحلية
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# إعدادات الصفحة وجعلها بعرض الشاشة لاستيعاب الجدول الجديد
st.set_page_config(page_title="باحث القطع الإلكترونية", page_icon="🔍", layout="wide")

STORES = {
    "BinaryTech": "https://binarytech-dz.com/?s={}&post_type=product",
    "Orbit DZ": "https://www.orbit-dz.com/?s={}&post_type=product",
    "PowerLab": "https://powerlab.dz/?s={}&post_type=product",
    "Dzinotech": "https://dzinotech.com/?s={}&post_type=product",
    "Tech1DZ": "https://tech1dz.com/?s={}&post_type=product",
    "Tikno Edutech": "https://tikno.edutech.dz/?s={}&post_type=product",
    "PowerTech": "https://powertech-dz.org/?s={}&post_type=product",
    "Tizitronic": "https://tizitronic.com/?s={}&post_type=product",
    "Sunset Electronics": "https://sunsetelectronics-dz.com/?s={}&post_type=product",
    "Dzduino": "https://dzduino.com/search?q={}",
    "MHTronic": "https://mhtronic.com/?s={}&post_type=product",
    "AcilShop": "https://acilshop.com/?s={}&post_type=product"
}

# def fetch_products(store_name, search_url):
#     """دالة ذكية لاستخراج حتى 4 منتجات باسمها وسعرها"""
#     headers = {
#         'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'
#     }
    
#     products_data = []
    
#     try:
#         # verify=False تتجاهل أخطاء الـ SSL التي تسببت في "خطأ في الاتصال"
#         response = requests.get(search_url, headers=headers, timeout=12, verify=False)
#         soup = BeautifulSoup(response.text, 'html.parser')
        
#         # البحث عن صناديق المنتجات بأسماء كلاسات متعددة لتشمل مواقع مختلفة
#         product_boxes = soup.select('.product, .product-layout, .item, .product-grid-item')
        
#         if not product_boxes:
#             return [] # لم يتم العثور على منتجات
            
#         # أخذ أول 4 منتجات فقط
#         for box in product_boxes[:4]:
            
#             # 1. استخراج اسم القطعة
#             name_element = box.select_one('.woocommerce-loop-product__title, h2, h3, .product-title, .name, .title')
#             product_name = name_element.text.strip() if name_element else "اسم غير معروف"
            
#             # 2. استخراج السعر (نبحث عن سعر التخفيض أولاً، ثم السعر العادي)
#             sale_price = box.select_one('ins .woocommerce-Price-amount, ins .price')
#             if sale_price:
#                 product_price = sale_price.text.strip()
#             else:
#                 regular_price = box.select_one('.woocommerce-Price-amount, .price, .product-price')
#                 product_price = regular_price.text.strip() if regular_price else "السعر غير ظاهر"
                
#             # 3. استخراج الرابط المباشر للقطعة
#             link_element = box.select_one('a')
#             product_link = link_element['href'] if link_element and 'href' in link_element.attrs else search_url
            
#             # تنظيف اسم المنتج من الفراغات الزائدة
#             product_name = " ".join(product_name.split())
            
#             products_data.append({
#                 "المتجر": store_name,
#                 "اسم القطعة": product_name,
#                 "السعر": product_price,
#                 "رابط الشراء المباشر": product_link
#             })
            
#         return products_data
        
#     except Exception as e:
#         return [{
#             "المتجر": store_name,
#             "اسم القطعة": "---",
#             "السعر": "خطأ في الاتصال بالمتجر",
#             "رابط الشراء المباشر": search_url
#         }]
def fetch_products(store_name, search_url):
    """دالة ذكية ومفلترة لاستخراج المنتجات الحقيقية فقط"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'
    }
    
    products_data = []
    
    try:
        response = requests.get(search_url, headers=headers, timeout=12, verify=False)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        product_boxes = soup.select('.product, .product-layout, .item, .product-grid-item')
        
        if not product_boxes:
            return []
            
        valid_count = 0
        for box in product_boxes:
            # التوقف عند الوصول لـ 4 منتجات حقيقية
            if valid_count >= 4:
                break
                
            # 1. فلتر الاسم: استخراج اسم القطعة وتخطي الصناديق الوهمية
            name_element = box.select_one('.woocommerce-loop-product__title, h2, h3, .product-title, .name, .title')
            if not name_element or not name_element.text.strip():
                continue # تخطي هذا العنصر لأنه ليس منتجاً حقيقياً
                
            product_name = " ".join(name_element.text.strip().split())
            
            # 2. استخراج السعر
            sale_price = box.select_one('ins .woocommerce-Price-amount, ins .price')
            if sale_price:
                product_price = sale_price.text.strip()
            else:
                regular_price = box.select_one('.woocommerce-Price-amount, .price, .product-price')
                product_price = regular_price.text.strip() if regular_price else "السعر غير ظاهر"
                
            # 3. فلتر الرابط: استخراج الرابط وتجنب أزرار السلة
            link_element = box.select_one('a.woocommerce-LoopProduct-link, a.product-image, a')
            product_link = link_element['href'] if link_element and 'href' in link_element.attrs else search_url
            
            if "?add-to-cart" in product_link:
                product_link = search_url # إرجاع رابط البحث إذا كان الرابط هو زر الإضافة للسلة
            
            products_data.append({
                "المتجر": store_name,
                "اسم القطعة": product_name,
                "السعر": product_price,
                "رابط الشراء المباشر": product_link
            })
            
            valid_count += 1
            
        return products_data
        
    except Exception as e:
        return [{
            "المتجر": store_name,
            "اسم القطعة": "---",
            "السعر": "خطأ في الاتصال بالمتجر",
            "رابط الشراء المباشر": search_url
        }]
st.title("🔍 محرك بحث القطع الإلكترونية - الجزائر")
st.write("يبحث هذا التطبيق في 12 متجراً ويجلب لك أفضل 4 نتائج من كل متجر.")
st.markdown("---")

search_query = st.text_input("أدخل اسم القطعة التي تبحث عنها (مثال: Arduino kit أو ESP32):")

if st.button("ابحث عن الأسعار الآن"):
    if search_query:
        st.info("جاري فحص جميع المتاجر... قد يستغرق الأمر حوالي 20 ثانية ⏳")
        
        safe_query = urllib.parse.quote(search_query)
        all_results = []
        
        # إنشاء شريط تقدم (Progress Bar) ليجعل الواجهة احترافية
        progress_bar = st.progress(0)
        total_stores = len(STORES)
        
        for index, (store_name, url_format) in enumerate(STORES.items()):
            final_search_url = url_format.format(safe_query)
            
            # جلب المنتجات للمتجر الحالي
            store_products = fetch_products(store_name, final_search_url)
            
            if not store_products:
                # إذا لم يتم العثور على أي قطعة في هذا المتجر
                all_results.append({
                    "المتجر": store_name,
                    "اسم القطعة": f"لم يتم العثور على '{search_query}'",
                    "السعر": "---",
                    "رابط الشراء المباشر": final_search_url
                })
            else:
                # إضافة المنتجات (الـ 4) إلى القائمة الشاملة
                all_results.extend(store_products)
                
            # تحديث شريط التقدم
            progress_bar.progress((index + 1) / total_stores)
            
            # استراحة بسيطة لتجنب حظر الـ IP
            time.sleep(1)
            
        st.success(f"اكتمل البحث عن: {search_query}!")
        
        # عرض الجدول بشكل منظم
        st.dataframe(
            all_results,
            column_config={
                "رابط الشراء المباشر": st.column_config.LinkColumn("اضغط هنا للذهاب للمنتج")
            },
            hide_index=True,
            use_container_width=True
        )
            
    else:
        st.warning("الرجاء إدخال اسم القطعة أولاً.")