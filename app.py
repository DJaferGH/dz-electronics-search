import streamlit as st
import urllib.parse
import requests
from bs4 import BeautifulSoup
import time
import urllib3
import google.generativeai as genai

# إعدادات الصفحة (يجب أن تكون في بداية الكود)
st.set_page_config(page_title="باحث القطع الإلكترونية", page_icon="🔍", layout="wide")

# إخفاء تحذيرات شهادات الأمان (SSL) المزعجة للمواقع المحلية
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ==========================================
# 1. إعداد الاتصال بالذكاء الاصطناعي (Gemini)
# ==========================================
try:
    # نستدعي المفتاح السري باستخدام اسم المتغير من إعدادات Streamlit السحابية
    API_KEY = st.secrets["GEMINI_API_KEY"]
    genai.configure(api_key=API_KEY)
    # استخدام نموذج سريع ومناسب للمهام النصية
    model = genai.GenerativeModel('gemini-1.5-flash')
    ai_ready = True
except Exception as e:
    ai_ready = False
    st.warning("⚠️ لم يتم العثور على مفتاح GEMINI_API_KEY في إعدادات Secrets. يرجى إضافته لتعمل ميزة البدائل الذكية.")

def get_ai_equivalents(part_name):
    if not ai_ready:
        return []
    
    try:
        # إعطاء أوامر صارمة للذكاء الاصطناعي ليرد بقائمة نصية فقط
        prompt = f"What are the direct electronic component equivalents for '{part_name}'? Return ONLY a comma-separated list of component names (e.g. BC548, 2N3904). If there are no obvious equivalents, return 'None'."
        
        response = model.generate_content(prompt)
        result = response.text.strip()
        
        if "None" in result or not result:
            return []
        
        # تنظيف النتيجة وتحويلها إلى قائمة من الكلمات
        equivalents = [x.strip().upper() for x in result.split(',') if x.strip()]
        return equivalents
    except Exception as e:
        st.error("حدث خطأ أثناء التواصل مع الذكاء الاصطناعي.")
        return []

# ==========================================
# 2. إعدادات المتاجر ودالة جلب البيانات
# ==========================================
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

# ==========================================
# 3. واجهة المستخدم (UI) المحدثة
# ==========================================
st.title("🔍 محرك بحث القطع الإلكترونية - الجزائر")
st.write("يبحث هذا التطبيق في 12 متجراً ويجلب لك أفضل 4 نتائج من كل متجر.")
st.markdown("---")

search_query = st.text_input("أدخل اسم القطعة التي تبحث عنها (مثال: Arduino kit أو 2N2222):")

# خيار تفعيل البدائل الذكية
use_ai = st.checkbox("✨ استخدم الذكاء الاصطناعي لاستنتاج البدائل والبحث عنها أيضاً")

if st.button("ابحث عن الأسعار الآن"):
    if search_query:
        # نبدأ بقائمة البحث تحتوي على القطعة الأصلية فقط
        parts_to_search = [search_query.strip()]
        
        # إذا تم تفعيل الزر وكان المفتاح جاهزاً
        if use_ai and ai_ready:
            with st.spinner("🤖 الذكاء الاصطناعي يبحث عن بدائل للقطعة..."):
                ai_equivalents = get_ai_equivalents(search_query)
                
            if ai_equivalents:
                st.success(f"اكتشف الذكاء الاصطناعي هذه البدائل وسيبحث عنها أيضاً: {', '.join(ai_equivalents)}")
                parts_to_search.extend(ai_equivalents) # دمج البدائل مع القطعة الأصلية
            else:
                st.info("لم يتمكن الذكاء الاصطناعي من العثور على بدائل دقيقة ومؤكدة لهذه القطعة.")
        
        st.info(f"جاري فحص المتاجر للقطع التالية: {', '.join(parts_to_search)}... ⏳")
        
        all_results = []
        
        # إنشاء شريط تقدم (Progress Bar)
        # عدد العمليات الكلي = عدد القطع (الأصلية + البدائل) × عدد المتاجر
        total_operations = len(parts_to_search) * len(STORES)
        progress_bar = st.progress(0)
        current_op = 0
        
        # حلقة البحث الشاملة (للقطعة الأصلية والبدائل)
        for part in parts_to_search:
            safe_query = urllib.parse.quote(part)
            
            for store_name, url_format in STORES.items():
                final_search_url = url_format.format(safe_query)
                
                # جلب المنتجات للمتجر الحالي والقطعة الحالية
                store_products = fetch_products(store_name, final_search_url)
                
                if not store_products:
                    # إذا لم يتم العثور على أي قطعة في هذا المتجر
                    all_results.append({
                        "المتجر": store_name,
                        "اسم القطعة": f"لم يتم العثور على '{part}'",
                        "السعر": "---",
                        "رابط الشراء المباشر": final_search_url
                    })
                else:
                    # إضافة المنتجات إلى القائمة الشاملة
                    all_results.extend(store_products)
                    
                # تحديث شريط التقدم
                current_op += 1
                progress_bar.progress(current_op / total_operations)
                
                # استراحة بسيطة لتجنب حظر الـ IP
                time.sleep(1)
                
        st.success("اكتمل البحث بنجاح!")
        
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
