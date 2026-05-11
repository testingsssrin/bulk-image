# Bulk Image Downloader

A Python tool to download all images from a website in bulk. This script scrapes a webpage, extracts image URLs, and downloads them concurrently with progress tracking.

## Features

- 🔍 **Smart Image Detection**: Extracts images from `<img>` tags, `<picture>` elements, `srcset` attributes, inline styles, and CSS files
- ⚡ **Concurrent Downloads**: Multi-threaded downloading for fast performance
- 🎯 **Flexible Filtering**: Filter by file extension, minimum/maximum file size
- 📊 **Progress Tracking**: Visual progress bar with tqdm
- 🔧 **Customizable**: Configurable output directory, number of workers, timeout settings

## Supported Image Formats

- JPG / JPEG
- PNG
- GIF
- WebP
- BMP
- SVG
- ICO

## Installation

### Prerequisites

- Python 3.6 or higher
- pip (Python package manager)

### Install Dependencies

```bash
pip install -r requirements.txt
```

Or install manually:

```bash
pip install requests beautifulsoup4 tqdm
```

## Usage

### Basic Usage

Download all images from a website:

```bash
python downloader.py https://example.com
```

### Specify Output Directory

```bash
python downloader.py https://example.com -o my_images
```

### Filter by File Extension

Download only JPG and PNG files:

```bash
python downloader.py https://example.com -e .jpg .png
```

### Filter by File Size

Download images between 10KB and 5MB:

```bash
python downloader.py https://example.com --min-size 10000 --max-size 5000000
```

### Adjust Concurrency

Use 20 concurrent threads:

```bash
python downloader.py https://example.com -w 20
```

### Full Options

```bash
python downloader.py https://example.com \
    -o downloaded_images \
    -e .jpg .png .gif \
    --min-size 1000 \
    --max-size 10000000 \
    -w 15 \
    -t 60
```

## Command Line Arguments

| Argument | Short | Description | Default |
|----------|-------|-------------|---------|
| `url` | - | URL of the website to scrape | (required) |
| `--output` | `-o` | Output directory for images | `downloaded_images` |
| `--extensions` | `-e` | File extensions to download | all supported |
| `--min-size` | - | Minimum file size in bytes | 0 |
| `--max-size` | - | Maximum file size in bytes | no limit |
| `--workers` | `-w` | Number of concurrent threads | 10 |
| `--timeout` | `-t` | Request timeout in seconds | 30 |

## Examples

### Download from a wallpaper site

```bash
python downloader.py https://wallpapersite.com -o wallpapers -e .jpg .png --min-size 50000
```

### Download product images

```bash
python downloader.py https://onlinestore.com/products -o product_images -w 20
```

### Quick download with defaults

```bash
python downloader.py https://blog.example.com
```

## How It Works

1. **Fetches** the webpage HTML content
2. **Parses** the HTML using BeautifulSoup
3. **Extracts** image URLs from:
   - `<img src="...">` tags
   - `<img data-src="...">` (lazy-loaded images)
   - `<picture>` and `<source srcset="...">` elements
   - Inline `style="background-image: url(...)"` attributes
   - Linked CSS stylesheets
4. **Filters** URLs by extension and size constraints
5. **Downloads** images concurrently using ThreadPoolExecutor
6. **Saves** images to the output directory with unique filenames

## Output

Images are saved to the specified output directory (default: `downloaded_images`). If a file with the same name exists, a number is appended (e.g., `image_1.jpg`, `image_2.jpg`).

## Troubleshooting

### No images found

- Ensure the website has `<img>` tags or background images
- Some websites use JavaScript to load images dynamically (this tool only scrapes static HTML)
- Try different extensions with `-e`

### Connection errors

- Check your internet connection
- Increase timeout with `-t 60`
- Some websites may block requests (try with a different User-Agent)

### Permission denied

- Ensure you have write permissions for the output directory
- Run with appropriate permissions on your system

## License

MIT License - feel free to use and modify as needed.

## Contributing

Contributions are welcome! Feel free to submit issues or pull requests.

## Disclaimer

Please respect website terms of service and copyright when downloading images. This tool is intended for personal use and legitimate purposes only.