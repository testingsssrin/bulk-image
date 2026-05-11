#!/usr/bin/env python3
"""
Bulk Image Downloader
A tool to download all images from a website.
"""

import os
import sys
import re
import argparse
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup
from tqdm import tqdm


class ImageDownloader:
    """A class to download images from a website."""
    
    SUPPORTED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.svg', '.ico'}
    
    def __init__(self, url, output_dir='downloaded_images', min_size=0, 
                 max_size=float('inf'), extensions=None, max_workers=10, timeout=30):
        """
        Initialize the ImageDownloader.
        
        Args:
            url: The URL to scrape for images
            output_dir: Directory to save downloaded images
            min_size: Minimum file size in bytes
            max_size: Maximum file size in bytes
            extensions: List of allowed extensions (e.g., ['.jpg', '.png'])
            max_workers: Number of concurrent download threads
            timeout: Request timeout in seconds
        """
        self.url = url
        self.output_dir = output_dir
        self.min_size = min_size
        self.max_size = max_size
        self.extensions = extensions or list(self.SUPPORTED_EXTENSIONS)
        self.max_workers = max_workers
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
    def create_output_dir(self):
        """Create the output directory if it doesn't exist."""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            print(f"Created output directory: {self.output_dir}")
    
    def get_page_content(self):
        """Fetch the page content from the URL."""
        try:
            response = self.session.get(self.url, timeout=self.timeout)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            print(f"Error fetching page: {e}")
            return None
    
    def extract_image_urls(self, html_content):
        """
        Extract all image URLs from the HTML content.
        
        Args:
            html_content: The HTML content to parse
            
        Returns:
            Set of image URLs
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        image_urls = set()
        
        # Find all img tags
        for img in soup.find_all('img'):
            src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
            if src:
                full_url = urljoin(self.url, src)
                image_urls.add(full_url)
        
        # Find images in picture tags
        for picture in soup.find_all('picture'):
            for source in picture.find_all('source'):
                srcset = source.get('srcset')
                if srcset:
                    # Parse srcset for URLs
                    for src_part in srcset.split(','):
                        url_part = src_part.strip().split()[0]
                        full_url = urljoin(self.url, url_part)
                        image_urls.add(full_url)
        
        # Find background images in style attributes
        for element in soup.find_all(style=True):
            style = element.get('style', '')
            urls = re.findall(r'url\(["\']?([^"\'()]+)["\']?\)', style)
            for url in urls:
                full_url = urljoin(self.url, url)
                image_urls.add(full_url)
        
        # Find images in CSS (link tags with background images)
        for link in soup.find_all('link', rel='stylesheet'):
            href = link.get('href')
            if href:
                css_url = urljoin(self.url, href)
                try:
                    css_response = self.session.get(css_url, timeout=self.timeout)
                    css_content = css_response.text
                    urls = re.findall(r'url\(["\']?([^"\'()]+\.(?:jpg|jpeg|png|gif|webp|svg))["\']?\)', css_content, re.IGNORECASE)
                    for url in urls:
                        full_url = urljoin(css_url, url)
                        image_urls.add(full_url)
                except requests.RequestException:
                    pass
        
        return image_urls
    
    def filter_by_extension(self, url):
        """Check if URL has a supported image extension."""
        parsed = urlparse(url)
        path = parsed.path.lower()
        return any(path.endswith(ext) for ext in self.extensions)
    
    def get_filename_from_url(self, url, response=None):
        """
        Generate a filename from the URL.
        
        Args:
            url: The image URL
            response: The HTTP response object
            
        Returns:
            A valid filename
        """
        parsed = urlparse(url)
        path = parsed.path
        
        # Get filename from path
        filename = os.path.basename(path)
        
        # If no filename, generate one
        if not filename:
            filename = f"image_{hash(url) % 100000}"
        
        # Check for extension
        _, ext = os.path.splitext(filename)
        if not ext:
            # Try to get extension from Content-Type header
            if response:
                content_type = response.headers.get('Content-Type', '')
                ext_map = {
                    'image/jpeg': '.jpg',
                    'image/png': '.png',
                    'image/gif': '.gif',
                    'image/webp': '.webp',
                    'image/svg+xml': '.svg',
                    'image/bmp': '.bmp',
                    'image/x-icon': '.ico',
                }
                ext = ext_map.get(content_type, '.jpg')
            else:
                ext = '.jpg'
            filename += ext
        
        # Sanitize filename
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        
        # Ensure unique filename
        base_path = os.path.join(self.output_dir, filename)
        if os.path.exists(base_path):
            name, ext = os.path.splitext(filename)
            counter = 1
            while os.path.exists(os.path.join(self.output_dir, f"{name}_{counter}{ext}")):
                counter += 1
            filename = f"{name}_{counter}{ext}"
        
        return filename
    
    def download_image(self, url):
        """
        Download a single image.
        
        Args:
            url: The image URL to download
            
        Returns:
            Tuple of (success, url, filename, size) or (False, url, error, None)
        """
        try:
            response = self.session.get(url, timeout=self.timeout, stream=True)
            response.raise_for_status()
            
            # Check content length
            content_length = int(response.headers.get('Content-Length', 0))
            if content_length > 0:
                if content_length < self.min_size:
                    return (False, url, "File too small", None)
                if content_length > self.max_size:
                    return (False, url, "File too large", None)
            
            # Get filename
            filename = self.get_filename_from_url(url, response)
            filepath = os.path.join(self.output_dir, filename)
            
            # Download and save
            content = response.content
            actual_size = len(content)
            
            if actual_size < self.min_size:
                return (False, url, "File too small", None)
            if actual_size > self.max_size:
                return (False, url, "File too large", None)
            
            with open(filepath, 'wb') as f:
                f.write(content)
            
            return (True, url, filename, actual_size)
            
        except Exception as e:
            return (False, url, str(e), None)
    
    def download_all(self):
        """
        Download all images from the URL.
        
        Returns:
            Dictionary with download statistics
        """
        self.create_output_dir()
        
        print(f"\nFetching page: {self.url}")
        html_content = self.get_page_content()
        
        if not html_content:
            return {"error": "Failed to fetch page content"}
        
        print("Extracting image URLs...")
        image_urls = self.extract_image_urls(html_content)
        
        # Filter by extension
        filtered_urls = [url for url in image_urls if self.filter_by_extension(url)]
        
        print(f"Found {len(image_urls)} image URLs")
        print(f"After extension filter: {len(filtered_urls)} images")
        
        if not filtered_urls:
            print("No images found to download.")
            return {"downloaded": 0, "failed": 0, "skipped": 0}
        
        print(f"\nDownloading {len(filtered_urls)} images with {self.max_workers} threads...\n")
        
        # Download images
        success_count = 0
        failed_count = 0
        results = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {executor.submit(self.download_image, url): url for url in filtered_urls}
            
            with tqdm(total=len(filtered_urls), desc="Downloading") as pbar:
                for future in as_completed(futures):
                    success, url, message, size = future.result()
                    if success:
                        success_count += 1
                        results.append({"url": url, "filename": message, "size": size})
                    else:
                        failed_count += 1
                    pbar.update(1)
        
        print(f"\n{'='*50}")
        print(f"Download complete!")
        print(f"  Success: {success_count}")
        print(f"  Failed: {failed_count}")
        print(f"  Output directory: {os.path.abspath(self.output_dir)}")
        print(f"{'='*50}")
        
        return {
            "downloaded": success_count,
            "failed": failed_count,
            "results": results
        }


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description='Bulk download images from a website',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s https://example.com
  %(prog)s https://example.com -o my_images
  %(prog)s https://example.com -e .jpg .png
  %(prog)s https://example.com --min-size 10000 --max-size 5000000
        """
    )
    
    parser.add_argument('url', help='URL of the website to scrape for images')
    parser.add_argument('-o', '--output', default='downloaded_images',
                        help='Output directory for downloaded images (default: downloaded_images)')
    parser.add_argument('-e', '--extensions', nargs='+', 
                        help='File extensions to download (default: all supported)')
    parser.add_argument('--min-size', type=int, default=0,
                        help='Minimum file size in bytes (default: 0)')
    parser.add_argument('--max-size', type=int, default=float('inf'),
                        help='Maximum file size in bytes (default: no limit)')
    parser.add_argument('-w', '--workers', type=int, default=10,
                        help='Number of concurrent download threads (default: 10)')
    parser.add_argument('-t', '--timeout', type=int, default=30,
                        help='Request timeout in seconds (default: 30)')
    
    args = parser.parse_args()
    
    # Validate URL
    parsed_url = urlparse(args.url)
    if not parsed_url.scheme:
        args.url = 'https://' + args.url
    
    # Create downloader and run
    downloader = ImageDownloader(
        url=args.url,
        output_dir=args.output,
        min_size=args.min_size,
        max_size=args.max_size,
        extensions=args.extensions,
        max_workers=args.workers,
        timeout=args.timeout
    )
    
    downloader.download_all()


if __name__ == '__main__':
    main()