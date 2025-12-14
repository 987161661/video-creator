import os
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from loguru import logger
import textwrap

class ThumbnailGenerator:
    def __init__(self):
        self.width = 720
        self.height = 1280
        # Try to find Chinese fonts
        self.font_path = "C:/Windows/Fonts/msyhbd.ttc" # Microsoft YaHei Bold
        if not os.path.exists(self.font_path):
             self.font_path = "C:/Windows/Fonts/msyh.ttc"
        if not os.path.exists(self.font_path):
             self.font_path = "C:/Windows/Fonts/simhei.ttf"
             
    def create_cover(self, title: str, subtitle: str, bg_image_path: str, output_path: str):
        """
        Generate a cover image with title and subtitle
        """
        try:
            # 1. Load Background
            if bg_image_path and os.path.exists(bg_image_path):
                img = Image.open(bg_image_path).convert("RGBA")
            else:
                # Default gradient or solid color
                img = Image.new('RGBA', (self.width, self.height), (20, 20, 20, 255))

            # Resize/Crop Background to fit 720x1280
            img_ratio = img.width / img.height
            target_ratio = self.width / self.height
            
            if img_ratio > target_ratio:
                # Image is wider, resize by height then crop width
                new_height = self.height
                new_width = int(img.width * (self.height / img.height))
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                left = (new_width - self.width) / 2
                img = img.crop((left, 0, left + self.width, self.height))
            else:
                # Image is taller, resize by width then crop height
                new_width = self.width
                new_height = int(img.height * (self.width / img.width))
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                top = (new_height - self.height) / 2
                img = img.crop((0, top, self.width, top + self.height))

            # Darken background for better text visibility
            overlay = Image.new('RGBA', img.size, (0, 0, 0, 100))
            img = Image.alpha_composite(img, overlay)

            draw = ImageDraw.Draw(img)

            # 2. Draw Title
            # Calculate font size based on title length
            title_font_size = 80
            if len(title) > 10:
                title_font_size = 60
            
            try:
                title_font = ImageFont.truetype(self.font_path, title_font_size)
            except:
                title_font = ImageFont.load_default()

            # Wrap title text
            wrapper = textwrap.TextWrapper(width=12) # Approx chars per line
            title_lines = wrapper.wrap(title)
            
            # Draw Title Lines (Centered)
            y_text = self.height * 0.3
            for line in title_lines:
                # Get bounding box using getbbox
                bbox = title_font.getbbox(line)
                # bbox is (left, top, right, bottom)
                line_width = bbox[2] - bbox[0]
                line_height = bbox[3] - bbox[1]
                
                # Draw text with outline/shadow
                x = (self.width - line_width) / 2
                
                # Shadow
                draw.text((x+4, y_text+4), line, font=title_font, fill=(0,0,0,200))
                # Main Text
                draw.text((x, y_text), line, font=title_font, fill="#FFD700") # Gold
                
                y_text += line_height + 20

            # 3. Draw Subtitle
            if subtitle:
                sub_font_size = 40
                try:
                    sub_font = ImageFont.truetype(self.font_path, sub_font_size)
                except:
                    sub_font = ImageFont.load_default()
                
                wrapper = textwrap.TextWrapper(width=18)
                sub_lines = wrapper.wrap(subtitle)
                
                y_text += 40 # Space between title and subtitle
                
                for line in sub_lines:
                    bbox = sub_font.getbbox(line)
                    line_width = bbox[2] - bbox[0]
                    line_height = bbox[3] - bbox[1]
                    
                    x = (self.width - line_width) / 2
                    
                    draw.text((x+2, y_text+2), line, font=sub_font, fill=(0,0,0,200))
                    draw.text((x, y_text), line, font=sub_font, fill="#FFFFFF")
                    
                    y_text += line_height + 10

            # 4. Save
            img = img.convert("RGB")
            img.save(output_path, quality=95)
            logger.info(f"Generated cover: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Cover generation failed: {e}")
            return None
