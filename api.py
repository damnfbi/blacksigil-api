from flask import Flask, request, jsonify
import requests
from bs4 import BeautifulSoup
import json
import re
from urllib.parse import urljoin

app = Flask(__name__)

def scrape_livegore_search(search_query):
    url = f"https://www.livegore.com/search?q={search_query}"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        results = []

        result_items = soup.find_all('div', class_='rb-q-list-item')
        
        for item in result_items:
            try:
                title_elem = item.find('div', class_='rb-q-item-title')
                if title_elem:
                    title_link = title_elem.find('a')
                    if title_link:
                        title = title_link.get_text(strip=True)
                        relative_link = title_link.get('href')
                        full_link = urljoin(url, relative_link) if relative_link else None
                else:
                    title = None
                    full_link = None
                
                category_elem = item.find('span', class_='metah-where-data')
                category = category_elem.find('a').get_text(strip=True) if category_elem else None
                
                view_elem = item.find('span', class_='rb-view-count-data')
                views = view_elem.get_text(strip=True) if view_elem else None
                
                comment_elem = item.find('span', class_='rb-a-count-data')
                comments = comment_elem.get_text(strip=True) if comment_elem else None
                
                vote_elem = item.find('span', class_='rb-netvote-count-data')
                votes = vote_elem.get_text(strip=True) if vote_elem else None
                
                boxa_elem = item.find('a', class_='boxa')
                image_url = None
                if boxa_elem and boxa_elem.get('style'):
                    style_attr = boxa_elem.get('style')
                    if 'background-image:url(' in style_attr:
                        match = re.search(r"background-image:url\('([^']+)'\)", style_attr)
                        if match:
                            image_url = match.group(1)
                            if image_url.startswith('//'):
                                image_url = 'https:' + image_url
                            elif image_url.startswith('/'):
                                image_url = urljoin(url, image_url)
                
                popup_elem = item.find('a', class_='popup qview')
                popup_link = popup_elem.get('href') if popup_elem else None
                if popup_link and not popup_link.startswith('http'):
                    popup_link = urljoin(url, popup_link)
                
                result = {
                    'title': title,
                    'url': full_link,
                    'popup_url': popup_link,
                    'category': category,
                    'image_url': image_url,
                    'views': views,
                    'comments': comments,
                    'votes': votes
                }
                
                if title:
                    results.append(result)
                    
            except Exception as e:
                print(f"error processing item: {e}")
                continue
        
        final_result = {
            'status': 'success',
            'search_query': search_query,
            'total_results': len(results),
            'results': results
        }
        
        return final_result
        
    except requests.RequestException as e:
        return {'status': 'error', 'message': f'request failed: {str(e)}'}
    except Exception as e:
        return {'status': 'error', 'message': f'scraping failed: {str(e)}'}

@app.route('/api', methods=['GET'])
def api_search():
    search_query = request.args.get('search', '')
    
    if not search_query:
        return jsonify({
            'status': 'error',
            'message': 'missing search parameter. use: /api?search=query'
        }), 400
    
    results = scrape_livegore_search(search_query)
    return jsonify(results)

@app.route('/api/<category>', methods=['GET'])
def api_category(category):
    results = scrape_livegore_search(category.upper())
    return jsonify(results)

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'service': 'livegore api'})

@app.route('/', methods=['GET'])
def home():
    return jsonify({
        'message': 'livegore search api',
        'endpoints': {
            '/api?search=query': 'search for any term',
            '/api/category': 'search for specific category',
            '/health': 'health check'
        },
        'example': '/api?search=mexican'
    })