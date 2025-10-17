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

import concurrent.futures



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

    column_gap = Inches(0.3)

    column_width = (Inches(10) - margin_left * 2 - column_gap) / 2

    content_height = Inches(5.8)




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

        gap = Inches(0.2)

        if len(images) == 1:


            img_top = margin_top + Inches(0.2)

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



def add_split_content_slide(prs, colors, title_text, body_text, image, image_on_right: bool = True):

    """Add a split layout slide with left text (50%) and right image (50%)."""

    blank_layout_index = 6 if len(prs.slide_layouts) > 6 else len(prs.slide_layouts) - 1
    slide = prs.slides.add_slide(prs.slide_layouts[blank_layout_index])

    # Title bar
    title_bar_height = Inches(0.9)
    title_bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(10), title_bar_height
    )
    title_bar.fill.solid()
    title_bar.fill.fore_color.rgb = colors['primary']
    title_bar.line.fill.background()

    # Title text
    title_box = slide.shapes.add_textbox(Inches(0.6), Inches(0.15), Inches(8.8), Inches(0.7))
    tf = title_box.text_frame
    tf.text = title_text
    tf.paragraphs[0].font.size = Pt(28)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = colors['light']

    # Content area
    margin_left = Inches(0.6)
    margin_top = Inches(1.2)
    total_width = Inches(10) - margin_left * 2
    half_width = total_width / 2
    content_height = Inches(5.8)

    # Compute positions based on which side the image should be
    text_left_x = margin_left if image_on_right else margin_left + half_width
    img_left_x = margin_left + half_width if image_on_right else margin_left

    # Text box (50%)
    text_box = slide.shapes.add_textbox(text_left_x, margin_top, half_width, content_height)
    text_tf = text_box.text_frame
    text_tf.clear()

    bullets = []
    for part in (body_text or '').replace('\r', '\n').split('\n'):
        for sentence in part.split('. '):
            sentence = sentence.strip().strip('-').strip()
            if sentence:
                bullets.append(sentence if sentence.endswith('.') else sentence + '.')
    if not bullets:
        bullets = [body_text or '']

    first = True
    for b in bullets[:8]:
        if first:
            p = text_tf.paragraphs[0]
            first = False
        else:
            p = text_tf.add_paragraph()
            p.level = 0
        p.text = b
        p.font.size = Pt(18)
        p.font.color.rgb = colors['dark']

    # Image box (50%)
    img_top = margin_top
    img_height = content_height

    path = image['filepath'] if isinstance(image, dict) else image
    if os.path.exists(path):
        pic = slide.shapes.add_picture(path, img_left_x, img_top, height=img_height)
        try:
            if pic.width > half_width:
                scale = half_width / pic.width
                pic.width = int(pic.width * scale)
                pic.height = int(pic.height * scale)
        except Exception:
            pass
        pic.line.color.rgb = colors['secondary']
        pic.line.width = Pt(2)

    # Accent divider between halves
    divider_x = Inches(0.6) + half_width if image_on_right else Inches(0.6) + half_width
    rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, divider_x - Inches(0.05), Inches(1.2), Inches(0.1), Inches(5.8))
    rect.fill.solid()
    rect.fill.fore_color.rgb = colors['accent']
    rect.line.fill.background()

    return slide



def deterministic_seed_from_text(text: str) -> int:

    """Generate a stable seed from text for deterministic but varied images."""

    if not text:

        return 42


    return abs(hash(text)) % 2_000_000_000



def generate_ai_image_to_path(prompt, upload_folder, seed: int | None = None, width: int = 1280, height: int = 720):

    """Try to generate an image with Gemini; fallback to a local placeholder.

    Returns absolute file path of the created image.
    """

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    filename_base = f"{timestamp}_ai_generated"

    out_path = os.path.join(upload_folder, filename_base + ".png")




    # Gemini attempts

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

                print(f"Successfully saved Gemini image to {out_path}")
                return out_path

        except Exception as e:
            print(f"Gemini Imagen method 1 failed: {e}")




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

                print(f"Successfully saved Gemini image (method 2) to {out_path}")
                return out_path

        except Exception as e:
            print(f"Gemini Imagen method 2 failed: {e}")

    except Exception as e:
        print(f"All Gemini attempts failed: {e}")




    def save_if_image(resp):

        ctype = resp.headers.get('Content-Type', '')

        if not ctype.startswith('image/') or not resp.content:

            return None

        ext = '.jpg' if 'jpeg' in ctype or 'jpg' in ctype else '.png'

        path = os.path.join(upload_folder, filename_base + ext)

        with open(path, 'wb') as f:

            f.write(resp.content)

        return path



    # Try Pollinations as fallback with better error handling
    try:
        # Enforce no-text constraint for Pollinations
        base_prompt = (prompt or 'modern presentation background').strip()
        negative_suffix = " | no text, no words, no typography, no captions, no logos, no watermarks"
        if 'no text' not in base_prompt.lower():
            pollinations_prompt = base_prompt + negative_suffix
        else:
            pollinations_prompt = base_prompt
        print(f"Trying Pollinations with prompt: {pollinations_prompt[:100]}...")
        if seed is None:
            seed = int(time.time() * 1000) % 2_000_000_000
        headers = {"User-Agent": "Mozilla/5.0"}
        url = f"https://image.pollinations.ai/prompt/{quote_plus(pollinations_prompt)}?width={int(width)}&height={int(height)}&seed={seed}"
        
        for attempt in range(3):
            try:
                print(f"Pollinations attempt {attempt + 1}...")
                resp = requests.get(url, headers=headers, timeout=(5, 10), allow_redirects=True)
                if resp.status_code == 200:
                    path = save_if_image(resp)
                    if path:
                        print(f"Successfully got image from Pollinations: {path}")
                        return path
                    else:
                        print("Pollinations returned invalid image")
                else:
                    print(f"Pollinations returned status {resp.status_code}")
            except Exception as e:
                print(f"Pollinations attempt {attempt + 1} failed: {e}")
            time.sleep(0.5)
    except Exception as e:
        print(f"All Pollinations attempts failed: {e}")




    # Last resort: generate a better placeholder locally

    img = Image.new('RGB', (int(width), int(height)), color=(248, 249, 250))

    draw = ImageDraw.Draw(img)
    
    # Create a modern gradient background
    for y in range(int(height)):
        color_ratio = y / max(1, int(height))
        r = int(240 + (255 - 240) * color_ratio)
        g = int(242 + (250 - 242) * color_ratio)
        b = int(245 + (255 - 245) * color_ratio)
        draw.line([(0, y), (int(width), y)], fill=(r, g, b))
    
    # Add subtle geometric elements
    draw.ellipse([100, 100, 300, 300], fill=(255, 255, 255, 30), outline=(200, 200, 200, 100))
    draw.ellipse([980, 400, 1180, 600], fill=(255, 255, 255, 20), outline=(200, 200, 200, 80))
    
    # Optional header bars without text to add structure
    draw.rectangle([(0, 0), (int(width), min(80, int(height)*0.12))], fill=(52, 58, 64))
    draw.rectangle([(0, min(80, int(height)*0.12)), (int(width), min(90, int(height)*0.125))], fill=(108, 117, 125))
    
    # Add centered content area
    content_text = (prompt or 'AI Generated Image').strip()[:60]
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 48)
        small_font = ImageFont.truetype("DejaVuSans.ttf", 24)
    except Exception:
        font = ImageFont.load_default()
        small_font = ImageFont.load_default()
    
    # Main title
    bbox = draw.textbbox((0, 0), content_text, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    draw.text(((int(width) - w) / 2, 200), content_text, fill=(52, 58, 64), font=font)
    
    # Subtitle
    subtitle = "AI Generated Visual"
    bbox_sub = draw.textbbox((0, 0), subtitle, font=small_font)
    w_sub = bbox_sub[2] - bbox_sub[0]
    draw.text(((int(width) - w_sub) / 2, 280), subtitle, fill=(108, 117, 125), font=small_font)
    
    # Add some decorative elements (no text)
    for i in range(5):
        x = 200 + i * 200
        y = 400 + i * 20
        draw.ellipse([x-10, y-10, x+10, y+10], fill=(108, 117, 125, 100))

    img.save(out_path)

    return out_path



def create_title_slide(prs, topic, template_key, colors):

    """Create a hero-style title slide with AI-generated background image."""


    blank_layout_index = 6 if len(prs.slide_layouts) > 6 else len(prs.slide_layouts) - 1

    slide = prs.slides.add_slide(prs.slide_layouts[blank_layout_index])




    bg_seed = deterministic_seed_from_text(topic + "_title")

    # Create a more relevant background image prompt
    user_topic = presentation_data.get('user_topic', topic)
    
    bg_prompt_parts = [
        f"Professional presentation background for: {user_topic}",
        "modern, clean, business style",
        "dark gradient or colorful abstract design",
        "minimal white, use dark blues, grays, or subtle colors",
        "high-quality, professional appearance",
        "suitable for text overlay",
        "no text, no words, no typography, no captions, no logos, no watermarks",
        "illustrative visual that conveys the topic concept"
    ]
    
    bg_prompt = " | ".join(bg_prompt_parts)

    bg_path = generate_ai_image_to_path(

        bg_prompt,

        app.config['UPLOAD_FOLDER'], seed=bg_seed, width=1920, height=1080
    )
    # Apply 50% black overlay only for the title slide background to improve readability
    try:
        if os.path.exists(bg_path):
            overlayed_path = os.path.splitext(bg_path)[0] + "_dark.png"
            with Image.open(bg_path).convert('RGBA') as base_img:
                black_overlay = Image.new('RGBA', base_img.size, (0, 0, 0, int(255 * 0.5)))
                composed = Image.alpha_composite(base_img, black_overlay)
                composed.convert('RGB').save(overlayed_path)
            bg_path = overlayed_path
    except Exception:
        pass




    try:

        slide.shapes.add_picture(bg_path, Inches(0), Inches(0), width=prs.slide_width, height=prs.slide_height)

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



def add_thanks_slide(prs, colors):

    """Add a minimalist 'Thanks for listening' closing slide."""

    blank_layout_index = 6 if len(prs.slide_layouts) > 6 else len(prs.slide_layouts) - 1
    slide = prs.slides.add_slide(prs.slide_layouts[blank_layout_index])

    # Dark background
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = colors['dark']

    # Accent top bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(10), Inches(0.3))
    bar.fill.solid()
    bar.fill.fore_color.rgb = colors['accent']
    bar.line.fill.background()

    # Centered text (B1, simple)
    box = slide.shapes.add_textbox(Inches(1.0), Inches(3.0), Inches(8.0), Inches(1.5))
    tf = box.text_frame
    tf.text = "Thanks for listening"
    tf.paragraphs[0].font.size = Pt(44)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = colors['light']
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER

    # Optional subtext
    sub = slide.shapes.add_textbox(Inches(2.5), Inches(4.2), Inches(5.0), Inches(0.8))
    stf = sub.text_frame
    stf.text = "Questions are welcome"
    stf.paragraphs[0].font.size = Pt(20)
    stf.paragraphs[0].font.color.rgb = colors['light']
    stf.paragraphs[0].alignment = PP_ALIGN.CENTER

    return slide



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
    
    


    # Save user topic
    presentation_data['user_topic'] = topic

    # Generate AI title from topic (fallback to topic itself)
    ai_title = (topic or '').strip()
    try:
        title_prompt = f"""
        User is requesting a presentation.
        Topic: {topic}

        Task: Generate a professional, short, compelling presentation title.
        Rules:
        - 3-8 words
        - No periods, no quotes
        - Return only the title
        - Use English language at CEFR B1 level (simple vocabulary)
        - Make it engaging and professional
        """
        resp = model.generate_content(title_prompt)
        proposed = (resp.text or '').strip()
        if proposed:
            ai_title = proposed.split('\n')[0].strip().strip('"').strip("'")
    except Exception:
        pass

    presentation_data['title'] = ai_title
    presentation_data['topic'] = ai_title

    presentation_data['template'] = template

    presentation_data['images'] = []

    presentation_data['slides'] = []

    presentation_data['requirements'] = requirements

    presentation_data['auto_ai_images'] = auto_ai_images

    
    
    return jsonify({'message': 'Sunum başlatıldı', 'topic': ai_title, 'template': template})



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
        Language level: CEFR B1 (simple words, short sentences, clear structure).
        Avoid complex grammar and uncommon vocabulary.
        
        For each slide provide:
        1. A short, punchy, compelling title
        2. A concise, informative body text (2–5 short sentences)
        3. How the images should support the message
        
        Style guidelines:
        - Modern and professional tone
        - Clear and easy to scan
        - Cohesive narrative flow
        - Keep language B1 level throughout
        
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
        # Set slide size to 16:9 Full HD ratio (13.333in x 7.5in)
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)
        
        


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

            # Create a more relevant fallback image
            user_topic = presentation_data.get('user_topic', presentation_data['topic'])
            
            fallback_prompt_parts = [
                f"Professional presentation image for: {user_topic}",
                "modern, clean, business presentation style",
                "high-quality, professional appearance",
                "relevant to the presentation topic",
                "no text, no words, no typography, no captions, no logos, no watermarks"
            ]
            
            fallback_prompt = " | ".join(fallback_prompt_parts)

            ai_img_path = generate_ai_image_to_path(

                fallback_prompt,

                app.config['UPLOAD_FOLDER'],

                seed=deterministic_seed_from_text(f"{user_topic}_fallback")

            )

            images_list.append({'filename': os.path.basename(ai_img_path), 'filepath': ai_img_path})



        images_for_slides = distribute_images_across_slides(

            images_list, len(ai_slides), max_per_slide=2

        )




        for i, slide_data in enumerate(ai_slides):

            imgs = images_for_slides[i] if i < len(images_for_slides) else []


            if not imgs:

                # Create a more contextual and relevant image prompt
                slide_title = slide_data.get('title', presentation_data['topic'])
                slide_content = slide_data.get('content', '')
                
                # Build a rich, contextual prompt for the image - prioritize slide title
                image_prompt_parts = [
                    f"Slide title: {slide_title}",
                    f"Slide content: {slide_content[:150]}",
                ]
                
                # Add visual style guidance (no text on image)
                image_prompt_parts.extend([
                    "professional business presentation style",
                    "clean, modern, high-quality",
                    "relevant to the content",
                    "suitable for corporate or educational use",
                    "avoid too much white background",
                    "use colors, gradients, or interesting backgrounds",
                    "no text, no words, no typography, no captions, no logos, no watermarks",
                    "illustrative rendering of the concept"
                ])
                
                base_prompt = " | ".join(image_prompt_parts)

                # If we plan a split layout (50/50), generate a portrait-ish image 960x1080
                target_w, target_h = 960, 1080
                ai_img_path = generate_ai_image_to_path(

                    base_prompt,

                    app.config['UPLOAD_FOLDER'],

                    seed=deterministic_seed_from_text(f"{slide_title}"),
                    width=target_w,
                    height=target_h

                )
                 
                imgs = [{'filename': os.path.basename(ai_img_path), 'filepath': ai_img_path, 'width': target_w, 'height': target_h}]

            # Choose split layout when exactly one image is present; otherwise use modern content layout
            if len(imgs) == 1:
                # Alternate sides: even slides -> image right, odd slides -> image left
                use_image_on_right = (i % 2 == 0)
                add_split_content_slide(
                    prs,
                    colors,
                    slide_data.get('title', presentation_data['topic']),
                    slide_data.get('content', ''),
                    imgs[0],
                    image_on_right=use_image_on_right
                )
            else:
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

        # Add closing slide
        add_thanks_slide(prs, colors)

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
        # Set slide size to 16:9 Full HD ratio (13.333in x 7.5in)
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)
        
        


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

