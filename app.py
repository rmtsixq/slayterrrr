import os

from flask import Flask, render_template, request, jsonify, send_file, send_from_directory

from werkzeug.utils import secure_filename

import google.generativeai as genai

from pptx import Presentation

from pptx.util import Inches, Pt

from pptx.enum.text import PP_ALIGN

from pptx.dml.color import RGBColor

from pptx.enum.shapes import MSO_SHAPE


from PIL import Image

from PIL import ImageDraw, ImageFont

import requests

from urllib.parse import quote_plus

import io

import base64

import json

from datetime import datetime

import time

import random



app = Flask(__name__)

app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

app.config['UPLOAD_FOLDER'] = 'uploads'

app.config['OUTPUT_FOLDER'] = 'output'




os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)





genai.configure(api_key="AIzaSyCG5fDsV9JVUoNWbnxGvB0hKvqMMjvxmJE")




model = genai.GenerativeModel("gemini-2.0-flash")




presentation_data = {

    'topic': '',

    'images': [],

    'slides': [],

    'template': 'modern',

    'requirements': '',

    'auto_ai_images': False

}




TEMPLATES = {

    'modern': {

        'name': 'Modern Minimalist',

        'colors': {

            'primary': RGBColor(255, 107, 107),

            'secondary': RGBColor(78, 205, 196),

            'accent': RGBColor(255, 206, 84),

            'dark': RGBColor(45, 45, 45),

            'light': RGBColor(255, 255, 255),

            'gray': RGBColor(200, 200, 200)

        }

    },

    'corporate': {

        'name': 'Corporate Professional',

        'colors': {

            'primary': RGBColor(0, 102, 204),

            'secondary': RGBColor(51, 51, 51),

            'accent': RGBColor(255, 153, 0),

            'dark': RGBColor(25, 25, 25),

            'light': RGBColor(255, 255, 255),

            'gray': RGBColor(150, 150, 150)

        }

    },

    'creative': {

        'name': 'Creative Vibrant',

        'colors': {

            'primary': RGBColor(255, 0, 128),

            'secondary': RGBColor(0, 255, 191),

            'accent': RGBColor(255, 255, 0),

            'dark': RGBColor(20, 20, 20),

            'light': RGBColor(255, 255, 255),

            'gray': RGBColor(180, 180, 180)

        }

    },

    'elegant': {

        'name': 'Elegant Classic',

        'colors': {

            'primary': RGBColor(139, 69, 19),

            'secondary': RGBColor(192, 192, 192),

            'accent': RGBColor(255, 215, 0),

            'dark': RGBColor(30, 30, 30),

            'light': RGBColor(250, 250, 250),

            'gray': RGBColor(160, 160, 160)

        }

    }

}



def distribute_images_across_slides(images, num_slides, max_per_slide=2):

    """Deterministically chunk images into at most max_per_slide per slide."""

    if num_slides <= 0:

        return []

    buckets = [[] for _ in range(num_slides)]

    idx = 0

    slide_idx = 0

    while idx < len(images):

        take = images[idx:idx + max_per_slide]

        buckets[slide_idx] = take

        idx += max_per_slide

        slide_idx = (slide_idx + 1) % num_slides

    return buckets



def add_modern_content_slide(prs, colors, title_text, body_text, images):

    """Add a modern, real designed content slide on a blank layout."""

    blank_layout_index = 6 if len(prs.slide_layouts) > 6 else len(prs.slide_layouts) - 1

    slide = prs.slides.add_slide(prs.slide_layouts[blank_layout_index])




    title_bar_height = Inches(0.9)

    title_bar = slide.shapes.add_shape(

        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(10), title_bar_height

    )

    title_bar.fill.solid()

    title_bar.fill.fore_color.rgb = colors['primary']

    title_bar.line.fill.background()



    title_box = slide.shapes.add_textbox(Inches(0.6), Inches(0.15), Inches(8.8), Inches(0.7))

    tf = title_box.text_frame

    tf.text = title_text

    tf.paragraphs[0].font.size = Pt(28)

    tf.paragraphs[0].font.bold = True

    tf.paragraphs[0].font.color.rgb = colors['light']




    margin_left = Inches(0.6)

    margin_top = Inches(1.2)

    column_gap = Inches(0.4)

    column_width = (Inches(10) - margin_left * 2 - column_gap) / 2

    content_height = Inches(5.4)




    left_box = slide.shapes.add_textbox(margin_left, margin_top, column_width, content_height)

    left_tf = left_box.text_frame

    left_tf.clear()



    bullets = []

    for part in (body_text or '').replace('\r', '\n').split('\n'):

        for sentence in part.split('. '):

            sentence = sentence.strip().strip('-').strip()

            if sentence:

                bullets.append(sentence if sentence.endswith('.') else sentence + '.')



    if not bullets:

        bullets = [body_text or '']



    first = True

    for b in bullets[:6]:

        if first:

            p = left_tf.paragraphs[0]

            first = False

        else:

            p = left_tf.add_paragraph()

            p.level = 0

        p.text = b

        p.font.size = Pt(18)

        p.font.color.rgb = colors['dark']




    img_left = margin_left + column_width + column_gap

    if images:

        gap = Inches(0.3)

        if len(images) == 1:


            img_top = margin_top + Inches(0.4)

            img_height = content_height - Inches(0.0)

            path = images[0]['filepath']

            if os.path.exists(path):


                pic = slide.shapes.add_picture(path, img_left, img_top, height=img_height)


                try:

                    if pic.width > column_width:

                        scale = column_width / pic.width

                        pic.width = int(pic.width * scale)

                        pic.height = int(pic.height * scale)

                except Exception:

                    pass

                pic.line.color.rgb = colors['secondary']

                pic.line.width = Pt(2)

        else:


            each_height = (content_height - gap - Inches(0.0)) / 2

            for idx, im in enumerate(images[:2]):

                img_top = margin_top + Inches(0.3) + idx * (each_height + gap)

                path = im['filepath']

                if os.path.exists(path):

                    pic = slide.shapes.add_picture(path, img_left, img_top, height=each_height)

                    try:

                        if pic.width > column_width:

                            scale = column_width / pic.width

                            pic.width = int(pic.width * scale)

                            pic.height = int(pic.height * scale)

                    except Exception:

                        pass

                    pic.line.color.rgb = colors['secondary']

                    pic.line.width = Pt(2)




    rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(6.9), Inches(9), Inches(0.1))

    rect.fill.solid()

    rect.fill.fore_color.rgb = colors['accent']

    rect.line.fill.background()



    return slide



def deterministic_seed_from_text(text: str) -> int:

    """Generate a stable seed from text for deterministic but varied images."""

    if not text:

        return 42


    return abs(hash(text)) % 2_000_000_000



def generate_ai_image_to_path(prompt, upload_folder, seed: int | None = None):

    """Try to generate an image with Gemini; fallback to a local placeholder.

    Returns absolute file path of the created image.
    """

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    filename_base = f"{timestamp}_ai_generated"

    out_path = os.path.join(upload_folder, filename_base + ".png")




    try:


        try:

            image_model = genai.GenerativeModel("imagen-3.0-generate")

            img_resp = image_model.generate_content(prompt)


            if hasattr(img_resp, 'generated_images') and img_resp.generated_images:

                img_bytes = img_resp.generated_images[0].image.image_bytes

            elif hasattr(img_resp, 'candidates') and img_resp.candidates:


                parts = getattr(img_resp.candidates[0].content, 'parts', [])

                img_bytes = None

                for p in parts:

                    if hasattr(p, 'inline_data') and getattr(p.inline_data, 'mime_type', '').startswith('image/'):

                        img_bytes = p.inline_data.data

                        break

            else:

                img_bytes = None



            if img_bytes:

                with open(out_path, 'wb') as f:

                    f.write(img_bytes if isinstance(img_bytes, (bytes, bytearray)) else base64.b64decode(img_bytes))

                return out_path

        except Exception:

            pass




        try:

            images_client = genai.ImagesClient()

            img_resp = images_client.generate(

                model="imagen-3.0-generate",

                prompt=prompt

            )

            if getattr(img_resp, 'images', None):

                image = img_resp.images[0]

                data = image.inline_data.data

                with open(out_path, 'wb') as f:

                    f.write(base64.b64decode(data))

                return out_path

        except Exception:

            pass

    except Exception:

        pass




    def save_if_image(resp):

        ctype = resp.headers.get('Content-Type', '')

        if not ctype.startswith('image/') or not resp.content:

            return None

        ext = '.jpg' if 'jpeg' in ctype or 'jpg' in ctype else '.png'

        path = os.path.join(upload_folder, filename_base + ext)

        with open(path, 'wb') as f:

            f.write(resp.content)

        return path



    try:


        if seed is None:

            seed = int(time.time() * 1000) % 2_000_000_000

        url = f"https://image.pollinations.ai/prompt/{quote_plus(prompt or 'modern presentation background')}?width=1280&height=720&seed={seed}"

        headers = {"User-Agent": "Mozilla/5.0"}

        for _ in range(2):

            r = requests.get(url, headers=headers, timeout=30, allow_redirects=True)

            path = save_if_image(r)

            if path:

                return path

            time.sleep(0.4)

    except Exception as e:

        print(f"Pollinations fetch error: {e}")




    try:

        keywords = quote_plus((prompt or 'abstract').split(':')[0])

        unsplash_url = f"https://source.unsplash.com/random/1280x720/?{keywords}"

        r = requests.get(unsplash_url, timeout=30, allow_redirects=True, headers={"User-Agent": "Mozilla/5.0"})

        path = save_if_image(r)

        if path:

            return path

    except Exception as e:

        print(f"Unsplash fetch error: {e}")




    try:

        keywords = quote_plus((prompt or 'abstract').split(':')[0])

        seed_q = seed if seed is not None else random.randint(1, 10_000_000)

        lf_url = f"https://loremflickr.com/1280/720/{keywords}?lock={seed_q}"

        r = requests.get(lf_url, timeout=30, allow_redirects=True)

        path = save_if_image(r)

        if path:

            return path

    except Exception as e:

        print(f"LoremFlickr fetch error: {e}")




    try:

        ps_url = f"https://picsum.photos/seed/{random.randint(1, 10_000_000)}/1280/720"

        r = requests.get(ps_url, timeout=30, allow_redirects=True)

        path = save_if_image(r)

        if path:

            return path

    except Exception as e:

        print(f"Picsum fetch error: {e}")




    img = Image.new('RGB', (1280, 720), color=(240, 242, 245))

    draw = ImageDraw.Draw(img)


    draw.rectangle([(0, 0), (1280, 120)], fill=(0, 102, 204))

    draw.rectangle([(0, 120), (1280, 140)], fill=(255, 206, 84))


    text = (prompt or 'AI Image').strip()[:120]

    try:

        font = ImageFont.truetype("DejaVuSans.ttf", 54)

    except Exception:

        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), text, font=font)

    w = bbox[2] - bbox[0]

    h = bbox[3] - bbox[1]

    draw.text(((1280 - w) / 2, (120 + (720 - 160 - h) / 2)), text, fill=(33, 37, 41), font=font)

    img.save(out_path)

    return out_path



def create_title_slide(prs, topic, template_key, colors):

    """Create a hero-style title slide with AI-generated background image."""


    blank_layout_index = 6 if len(prs.slide_layouts) > 6 else len(prs.slide_layouts) - 1

    slide = prs.slides.add_slide(prs.slide_layouts[blank_layout_index])




    bg_seed = deterministic_seed_from_text(topic + "_title")

    bg_path = generate_ai_image_to_path(

        f"{topic}, modern professional presentation background, soft gradient, bokeh, photo-realistic, minimal clutter",

        app.config['UPLOAD_FOLDER'], seed=bg_seed

    )




    try:

        slide.shapes.add_picture(bg_path, Inches(0), Inches(0), width=Inches(10), height=Inches(7.5))

    except Exception:


        background = slide.background

        fill = background.fill

        fill.solid()

        fill.fore_color.rgb = colors['dark']







    title_box = slide.shapes.add_textbox(Inches(1.0), Inches(2.6), Inches(8.0), Inches(2.2))

    tf = title_box.text_frame

    tf.text = topic

    tf.paragraphs[0].font.size = Pt(48)

    tf.paragraphs[0].font.bold = True

    tf.paragraphs[0].font.color.rgb = colors['light']

    tf.paragraphs[0].alignment = PP_ALIGN.CENTER



    subtitle_box = slide.shapes.add_textbox(Inches(2.5), Inches(4.2), Inches(5.0), Inches(0.8))

    stf = subtitle_box.text_frame

    stf.text = "Modern AI Presentation"

    stf.paragraphs[0].font.size = Pt(20)

    stf.paragraphs[0].font.color.rgb = colors['light']

    stf.paragraphs[0].alignment = PP_ALIGN.CENTER



def create_modern_title(slide, topic, colors):

    """Modern minimalist title slide"""


    background = slide.background

    fill = background.fill

    fill.solid()

    fill.fore_color.rgb = colors['dark']
    
    


    title = slide.shapes.title

    title.text = topic

    title.text_frame.paragraphs[0].font.size = Pt(48)

    title.text_frame.paragraphs[0].font.color.rgb = colors['primary']

    title.text_frame.paragraphs[0].font.bold = True
    
    


    subtitle = slide.placeholders[1]

    subtitle.text = "presentation"

    subtitle.text_frame.paragraphs[0].font.size = Pt(24)

    subtitle.text_frame.paragraphs[0].font.color.rgb = colors['secondary']
    
    


    rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(6), Inches(9), Inches(0.3))

    rect.fill.solid()

    rect.fill.fore_color.rgb = colors['accent']

    rect.line.fill.background()



def create_corporate_title(slide, topic, colors):

    """Corporate professional title slide"""


    background = slide.background

    fill = background.fill

    fill.solid()

    fill.fore_color.rgb = colors['light']
    
    


    title = slide.shapes.title

    title.text = topic

    title.text_frame.paragraphs[0].font.size = Pt(44)

    title.text_frame.paragraphs[0].font.color.rgb = colors['primary']

    title.text_frame.paragraphs[0].font.bold = True
    
    


    subtitle = slide.placeholders[1]

    subtitle.text = "Professional Presentation"

    subtitle.text_frame.paragraphs[0].font.size = Pt(20)

    subtitle.text_frame.paragraphs[0].font.color.rgb = colors['secondary']
    
    


    rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(10), Inches(0.8))

    rect.fill.solid()

    rect.fill.fore_color.rgb = colors['primary']

    rect.line.fill.background()



def create_creative_title(slide, topic, colors):

    """Creative vibrant title slide"""


    background = slide.background

    fill = background.fill

    fill.solid()

    fill.fore_color.rgb = colors['dark']
    
    


    title = slide.shapes.title

    title.text = topic

    title.text_frame.paragraphs[0].font.size = Pt(52)

    title.text_frame.paragraphs[0].font.color.rgb = colors['primary']

    title.text_frame.paragraphs[0].font.bold = True
    
    


    subtitle = slide.placeholders[1]

    subtitle.text = "presentation"

    subtitle.text_frame.paragraphs[0].font.size = Pt(28)

    subtitle.text_frame.paragraphs[0].font.color.rgb = colors['secondary']
    
    


    for i in range(3):

        rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 

                                    Inches(1 + i*2), Inches(6), Inches(1.5), Inches(0.2))

        rect.fill.solid()

        rect.fill.fore_color.rgb = colors['accent']

        rect.line.fill.background()



def create_elegant_title(slide, topic, colors):

    """Elegant classic title slide"""


    background = slide.background

    fill = background.fill

    fill.solid()

    fill.fore_color.rgb = colors['light']
    
    


    title = slide.shapes.title

    title.text = topic

    title.text_frame.paragraphs[0].font.size = Pt(42)

    title.text_frame.paragraphs[0].font.color.rgb = colors['primary']

    title.text_frame.paragraphs[0].font.bold = True
    
    


    subtitle = slide.placeholders[1]

    subtitle.text = "presentation"

    subtitle.text_frame.paragraphs[0].font.size = Pt(22)

    subtitle.text_frame.paragraphs[0].font.color.rgb = colors['secondary']
    
    


    rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(1.5), Inches(9), Inches(4))

    rect.fill.background()

    rect.line.color.rgb = colors['accent']

    rect.line.width = Pt(2)



@app.route('/')

def index():

    return render_template('step1.html')



@app.route('/step2')

def step2():

    return render_template('step2.html')



@app.route('/step3')

def step3():

    return render_template('step3.html')



@app.route('/step4')

def step4():

    return render_template('step4.html')



@app.route('/api/start-presentation', methods=['POST'])

def start_presentation():

    data = request.get_json()

    topic = data.get('topic', '')

    template = data.get('template', 'modern')

    requirements = data.get('requirements', '')

    auto_ai_images = bool(data.get('auto_ai_images', False))

    
    
    if not topic:

        return jsonify({'error': 'Konu boş olamaz'}), 400
    
    


    presentation_data['topic'] = topic

    presentation_data['template'] = template

    presentation_data['images'] = []

    presentation_data['slides'] = []

    presentation_data['requirements'] = requirements

    presentation_data['auto_ai_images'] = auto_ai_images

    
    
    return jsonify({'message': 'Sunum başlatıldı', 'topic': topic, 'template': template})



@app.route('/api/get-templates')

def get_templates():

    return jsonify({

        'templates': {key: {'name': value['name']} for key, value in TEMPLATES.items()}

    })



@app.route('/api/upload-image', methods=['POST'])

def upload_image():

    if 'image' not in request.files:

        return jsonify({'error': 'Resim dosyası bulunamadı'}), 400
    
    
    
    file = request.files['image']

    if file.filename == '':

        return jsonify({'error': 'Dosya seçilmedi'}), 400
    
    
    
    if file:

        filename = secure_filename(file.filename)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        filename = f"{timestamp}_{filename}"

        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

        file.save(filepath)
        
        


        image_data = {

            'filename': filename,

            'filepath': filepath,

            'description': '',

            'purpose': ''

        }

        presentation_data['images'].append(image_data)

        
        
        return jsonify({

            'message': 'Resim yüklendi',

            'filename': filename,

            'image_id': len(presentation_data['images']) - 1

        })



@app.route('/api/test-gemini')

def test_gemini():

    try:


        response = model.generate_content("Hello, this is a test. Please respond with 'API working'")

        return jsonify({'status': 'success', 'response': response.text})

    except Exception as e:

        return jsonify({'status': 'error', 'message': str(e)})



@app.route('/api/get-images')

def get_images():

    return jsonify({'images': presentation_data['images']})



@app.route('/api/describe-image', methods=['POST'])

def describe_image():

    data = request.get_json()

    image_id = data.get('image_id')

    description = data.get('description', '')

    purpose = data.get('purpose', '')

    
    
    if image_id is None or image_id >= len(presentation_data['images']):

        return jsonify({'error': 'Geçersiz resim ID'}), 400
    
    
    
    presentation_data['images'][image_id]['description'] = description

    presentation_data['images'][image_id]['purpose'] = purpose

    
    
    return jsonify({'message': 'Resim açıklaması kaydedildi'})



@app.route('/api/generate-slides', methods=['POST'])

def generate_slides():

    try:


        prompt = f"""
        Topic: {presentation_data['topic']}
        
        Uploaded images and their notes:
        """

        
        
        for i, img in enumerate(presentation_data['images']):

            prompt += f"""
        Resim {i+1}: {img['description']}
        Kullanım amacı: {img['purpose']}
        """

        


        if presentation_data.get('requirements'):

            prompt += f"""
        
        User optional requirements (important):
        {presentation_data['requirements']}
        """


        
        prompt += """
        
        Create a professional, modern, visually compelling PowerPoint presentation in ENGLISH.
        
        For each slide provide:
        1. A short, punchy, compelling title
        2. A concise, informative body text (2–5 sentences)
        3. How the images should support the message
        
        Style guidelines:
        - Modern and professional tone
        - Clear and easy to scan
        - Cohesive narrative flow
        
        Return strictly in JSON:
        {
            "slides": [
                {
                    "title": "Compelling Slide Title",
                    "content": "Concise, informative body text. Explains the idea and ties to the images.",
                    "image_usage": "Which images are used and how they support the message"
                }
            ]
        }
        """
        
        
        
        try:
            response = model.generate_content(prompt)
            content = response.text
        except Exception as e:
            print(f"Gemini API error: {e}")
            # Fallback: create basic slides without AI
            content = f'''{{
                "slides": [
                    {{
                        "title": "{presentation_data['topic']}",
                        "content": "This is a professional presentation about {presentation_data['topic']}. The content covers key points and important information.",
                        "image_usage": "Images will be automatically added to support the content"
                    }},
                    {{
                        "title": "Key Points",
                        "content": "Here are the main points to consider: 1. Important aspect one. 2. Critical factor two. 3. Essential element three.",
                        "image_usage": "Visual aids will enhance understanding"
                    }},
                    {{
                        "title": "Conclusion",
                        "content": "In summary, {presentation_data['topic']} is an important topic that requires attention and understanding.",
                        "image_usage": "Final visual to reinforce the message"
                    }}
                ]
            }}'''
        
        


        try:


            start_idx = content.find('{')

            end_idx = content.rfind('}') + 1

            json_str = content[start_idx:end_idx]

            slides_data = json.loads(json_str)

            
            
            presentation_data['slides'] = slides_data['slides']
            
            
            
        except (json.JSONDecodeError, ValueError) as e:


            presentation_data['slides'] = [

                {

                    'title': presentation_data['topic'],

                    'content': 'Generating content...',

                    'image_usage': 'Images will be incorporated'

                }

            ]

        


        prs = Presentation()
        
        


        template_key = presentation_data.get('template', 'modern')

        template = TEMPLATES[template_key]

        colors = template['colors']
        
        


        create_title_slide(prs, presentation_data['topic'], template_key, colors)
        
        


        ai_slides = presentation_data['slides']

        min_required = max(1, (len(presentation_data['images']) + 1) // 2)

        if len(ai_slides) < min_required:


            while len(ai_slides) < min_required:

                ai_slides.append({

                    'title': presentation_data['topic'],

                    'content': 'Devam',

                    'image_usage': ''

                })




        images_list = list(presentation_data['images'])

        if not images_list and presentation_data.get('auto_ai_images'):

            ai_img_path = generate_ai_image_to_path(

                f"{presentation_data['topic']} için modern, profesyonel bir sunum görseli, high-quality, photo-realistic",

                app.config['UPLOAD_FOLDER'],

                seed=deterministic_seed_from_text(presentation_data['topic'] + "_fallback")

            )

            images_list.append({'filename': os.path.basename(ai_img_path), 'filepath': ai_img_path})



        images_for_slides = distribute_images_across_slides(

            images_list, len(ai_slides), max_per_slide=2

        )




        for i, slide_data in enumerate(ai_slides):

            imgs = images_for_slides[i] if i < len(images_for_slides) else []


            if not imgs:

                base_prompt = f"{slide_data.get('title', presentation_data['topic'])}: {slide_data.get('content', '')[:200]}"

                ai_img_path = generate_ai_image_to_path(

                    base_prompt + ", modern, professional, photo-realistic, clean composition",

                    app.config['UPLOAD_FOLDER'],

                    seed=deterministic_seed_from_text(base_prompt)

                )

                imgs = [{'filename': os.path.basename(ai_img_path), 'filepath': ai_img_path}]

            add_modern_content_slide(

                prs,

                colors,

                slide_data.get('title', presentation_data['topic']),

                slide_data.get('content', ''),

                imgs

            )

        


        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        filename = f"sunum_{timestamp}.pptx"

        filepath = os.path.join(app.config['OUTPUT_FOLDER'], filename)

        prs.save(filepath)

        
        
        return jsonify({

            'message': 'PowerPoint sunumu oluşturuldu!',

            'slides': presentation_data['slides'],

            'filename': filename,

            'download_url': f'/api/download/{filename}',

            'view_url': f'/view/{filename}'

        })
        
        
        
    except Exception as e:

        return jsonify({'error': f'Slayt oluşturma hatası: {str(e)}'}), 500



@app.route('/api/create-powerpoint', methods=['POST'])

def create_powerpoint():

    try:


        prs = Presentation()
        
        


        title_slide_layout = prs.slide_layouts[0]

        slide = prs.slides.add_slide(title_slide_layout)

        title = slide.shapes.title

        subtitle = slide.placeholders[1]

        
        
        title.text = presentation_data['topic']

        subtitle.text = "AI ile Oluşturulan Sunum"
        
        


        for slide_data in presentation_data['slides']:

            content_slide_layout = prs.slide_layouts[1]

            slide = prs.slides.add_slide(content_slide_layout)

            
            
            title = slide.shapes.title

            content = slide.placeholders[1]

            
            
            title.text = slide_data['title']

            content.text = slide_data['content']
            
            


            if presentation_data['images']:

                try:


                    img_path = presentation_data['images'][0]['filepath']

                    if os.path.exists(img_path):

                        slide.shapes.add_picture(img_path, Inches(6), Inches(2), 

                                              width=Inches(3), height=Inches(2))

                except Exception as e:

                    print(f"Resim ekleme hatası: {e}")
        
        


        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        filename = f"sunum_{timestamp}.pptx"

        filepath = os.path.join(app.config['OUTPUT_FOLDER'], filename)

        prs.save(filepath)

        
        
        return jsonify({

            'message': 'PowerPoint dosyası oluşturuldu',

            'filename': filename,

            'download_url': f'/api/download/{filename}'

        })
        
        
        
    except Exception as e:

        return jsonify({'error': f'PowerPoint oluşturma hatası: {str(e)}'}), 500



@app.route('/uploads/<filename>')

def uploaded_file(filename):

    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)



@app.route('/view/<filename>')

def view_presentation(filename):

    filepath = os.path.join(app.config['OUTPUT_FOLDER'], filename)

    if os.path.exists(filepath):

        return render_template('viewer.html', filename=filename)

    else:

        return jsonify({'error': 'Dosya bulunamadı'}), 404



@app.route('/api/download/<filename>')

def download_file(filename):

    filepath = os.path.join(app.config['OUTPUT_FOLDER'], filename)

    if os.path.exists(filepath):

        return send_file(filepath, as_attachment=True)

    else:

        return jsonify({'error': 'Dosya bulunamadı'}), 404



@app.route('/api/generate-ai-image', methods=['POST'])

def generate_ai_image():

    data = request.get_json()

    prompt = data.get('prompt', '')

    
    
    if not prompt:

        return jsonify({'error': 'Prompt boş olamaz'}), 400
    
    
    
    try:


        image_prompt = f"""
        Bu prompt için profesyonel bir görsel açıklaması oluştur: {prompt}
        
        Açıklama şu özellikleri içermeli:
        - Görsel stil (modern, minimalist, profesyonel)
        - Renk paleti
        - Kompozisyon
        - Detaylar
        
        Kısa ve net bir açıklama yap.
        """

        
        
        response = model.generate_content(image_prompt)

        image_description = response.text
        
        


        return jsonify({

            'message': 'AI görsel açıklaması oluşturuldu',

            'description': image_description,

            'note': 'Gerçek görsel oluşturma için DALL-E veya benzeri servis gerekli'

        })
        
        
        
    except Exception as e:

        return jsonify({'error': f'AI görsel oluşturma hatası: {str(e)}'}), 500



if __name__ == '__main__':

    app.run(debug=True, use_reloader=False, host='0.0.0.0', port=5001)

