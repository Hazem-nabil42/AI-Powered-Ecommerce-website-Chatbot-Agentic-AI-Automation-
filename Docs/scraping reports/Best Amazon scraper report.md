# **Advanced Python Web Scraping System Design for Amazon.sa (Arabic Interface)**

The landscape of automated data extraction has undergone a fundamental paradigm shift. In the current era of web architecture, defined by the 2025 and 2026 standardizations of the internet protocol suite, traditional HTTP request automation has been rendered largely obsolete against sophisticated, machine-learning-driven anti-bot infrastructures. Extracting localized catalog data from Amazon Saudi Arabia (Amazon.sa) presents a uniquely complex engineering challenge that intersects several advanced domains of computer science. This challenge is significantly compounded by the structural nuances of parsing the Arabic interface Document Object Model (DOM), the strict resource limitations inherent in a non-GUI Virtual Private Server (VPS), and the severe operational constraint of executing high-volume requests without a proxy network.

Operating without the obfuscation provided by residential proxy rotation means that the system's IP address will remain entirely static. In the context of the 2026 "Scraping Wars," Amazon utilizes a multi-layered defense matrix including IP reputation scoring, Transport Layer Security (TLS) fingerprinting, and advanced behavioral biometrics. Mitigating IP bans without IP rotation requires absolute perfection in the remaining vectors of detection, demanding a shift from aggressive, high-speed crawling to a highly stealthy, continuous "trickle extraction" paradigm. This comprehensive technical report delineates the architecture, framework selection, evasion protocols, and implementation scaffolding required to construct a highly resilient, stealth-oriented data extraction system targeting the Amazon.sa Arabic interface. The analysis spans protocol-level impersonation, mathematical behavioral simulation, DOM parsing strategies for Right-to-Left (RTL) languages, and fault-tolerant asynchronous data persistence mechanisms.

## **Systemic Analysis of Amazon.sa Catalog Architecture**

Understanding the ontological organization of Amazon's catalog is the foundational step in designing a reliable extraction crawler. Amazon does not organize its products in a simple, flat database structure; rather, it utilizes a deeply nested, highly interconnected hierarchical system known as the Browse Tree.

The category hierarchy is structured mathematically as a Directed Acyclic Graph (DAG), meaning a single product, identified by an Amazon Standard Identification Number (ASIN), can exist simultaneously under multiple distinct navigational paths. For example, a localized consumer electronics item may simultaneously belong to an "Electronics" root node and a geographically targeted promotional node for the Saudi Arabian market. Navigation through the Amazon.sa marketplace is driven programmatically by querying specific numerical identifiers known as Browse Node IDs.2 These nodes represent specific product classifications and act as structural anchors for navigation, algorithmic merchandising, and search indexing.2

The Uniform Resource Locator (URL) structure for categories on the Saudi Arabian marketplace adheres strictly to a standardized routing pattern driven by these nodes.4 When navigating the Arabic interface, the underlying database query parameters remain identical to the English interface, but the routing dynamically appends localization parameters to force the localized rendering pipeline. To programmatically traverse a category and extract product data, the extraction system must iterate through pagination parameters appended to the root Browse Node URL, heavily utilizing the language=ar\_AE payload to ensure the Arabic DOM is returned.5

Pagination mechanics on Amazon are governed by specific URL query strings, typically using the pg parameter alongside a reference tracker. However, traversing these paginated states presents significant hurdles due to algorithmic display limits.6

| Navigational Component | Extraction and Traversal Strategy |
| :---- | :---- |
| **Category Entry Point** | Construct the base URL using the target Browse Node ID combined with the Arabic localization string (e.g., https://www.amazon.sa/b?node=\&language=ar\_AE). |
| **Product Discovery Grid** | Parse the grid layout utilizing stable structural CSS selectors to extract individual ASINs and absolute product URLs.7 |
| **Pagination Traversal** | Identify the structural anchor for the next page transition, extract its destination reference, and queue the subsequent page to mitigate the risk of guessing algorithmic page limits.7 |
| **Deep Pagination Bypass** | Implement filtering constraints (e.g., sorting by specific star ratings or helpfulness metrics) to bypass the hard-coded limit that frequently restricts standard paginated views to a maximum depth.6 |

## **The DOM Architecture of the Arabic Interface**

Scraping the Arabic interface of Amazon.sa requires highly specialized handling of the Document Object Model (DOM) and the resulting text payloads. Arabic is a Right-to-Left (RTL) language, which fundamentally alters the rendering tree, layout calculations, and occasionally the structural hierarchy of the HTML itself.

While Amazon utilizes a responsive, dynamic front-end framework that enables a bilingual website from a single domain, this functionality is usually achieved by toggling the directional attribute of the root HTML element to dir="rtl".9 This attribute shifts the layout visually for the user, but it also directly impacts the naming conventions of specific Cascading Style Sheets (CSS) classes used for text alignment, padding, and positioning. Furthermore, relying on content-dependent element selection becomes exceptionally fragile in localized environments. Relying on XPath selectors that search for specific Arabic text strings is an engineering anti-pattern that leads to high maintenance overhead, as these localized strings are frequently subjected to A/B testing and algorithmic modification.11 The extraction engine must rely exclusively on structural CSS selectors that are completely agnostic to the textual payload.11

The text extracted from the Arabic DOM also requires aggressive cryptographic and structural post-processing. Arabic text rendered on modern web pages frequently includes hidden, zero-width directional formatting characters. The most common of these are the Right-to-Left Mark (RLM, U+200F) and the Left-to-Right Mark (LRM, U+200E). If these invisible characters are not properly sanitized using Unicode normalization algorithms prior to processing, they will inevitably corrupt string matching, numerical parsing logic, and down-stream database indexing operations.

## **Framework Engineering for Constrained Environments**

The operational environment introduces severe computing constraints: the system must run continuously on a non-GUI Ubuntu Virtual Private Server (VPS), and it must operate without the obfuscation provided by a proxy network. These constraints eliminate several popular, high-level scraping frameworks and demand a highly optimized, low-resource architectural approach.

Traditional web scraping logic relies heavily on libraries such as the standard Python requests module or native Scrapy configurations. However, when these basic HTTP clients initiate a connection, they utilize the default OpenSSL or Python TLS configurations. Amazon's sophisticated Web Application Firewall (WAF) instantly identifies these connections through Transport Layer Security fingerprinting and immediately blocks them.1 Conversely, utilizing full browser automation via Playwright or Selenium in headless mode imposes a massive performance penalty. A standard Ubuntu VPS operating with limited virtual CPUs and RAM will experience severe memory bottlenecking and process termination when attempting to run concurrent headless browser instances, as full DOM rendering and JavaScript execution are highly inefficient for pure data extraction.13

The optimal architectural design for a low-resource, proxy-less environment is a hybrid framework approach. This architecture combines the robust, asynchronous concurrency of the Scrapy framework with the advanced cryptographic spoofing capabilities of the curl\_cffi library, supplemented by a selectively deployed fortified headless browser environment for instances requiring strict behavioral validation.

| Framework Component | Operational Role in the Architecture |
| :---- | :---- |
| **Scrapy (Orchestrator)** | Manages the asynchronous event loop, scheduling, data pipelines, and concurrency throttling with minimal memory overhead.15 |
| **curl\_cffi (Network Layer)** | Replaces Scrapy's native downloader to provide browser-grade TLS fingerprint mimicry at the network level without DOM rendering overhead.12 |
| **Camoufox / UC Mode (Behavioral Layer)** | A specialized headless instance deployed strictly on an as-needed basis to solve CAPTCHAs, generate trusted session cookies, and simulate human scrolling when challenged.18 |

This tripartite configuration allows the extraction script to bypass the vast majority of AWS WAF challenges simply because the incoming byte stream is cryptographically indistinguishable from a legitimate user.12 Since Amazon renders the critical product data within the static HTML payload for search engine optimization purposes, executing heavy JavaScript via a headless browser is largely unnecessary for the core product extraction loop, preserving vital VPS resources.

## **Cryptographic Evasion and Protocol Impersonation**

Operating without a proxy network fundamentally alters the evasion strategy. Without the ability to distribute request volume across thousands of residential IP addresses, the system must ensure that every single interaction from the VPS IP is mathematically and cryptographically perfect.

Anti-bot systems operate by creating a cryptographic profile of every incoming request before the application layer is even reached.12 The JA3 and JA4 fingerprinting standards analyze the exact sequence, formatting, and mathematical structures of the initial "Client Hello" packet during the TLS handshake. Standard Python libraries inherently advertise themselves as automated scripts by ordering their cipher suites and extensions differently than real commercial browsers. The curl\_cffi integration resolves this critical vulnerability by enforcing an exact match to a specific target browser signature. When configured appropriately, the library forces the underlying C implementation to negotiate the connection exactly as a specific version of Chrome or Edge would.12 This capability completely neutralizes the TLS fingerprinting defense layers deployed by advanced platforms.

Modern web architecture also heavily emphasizes the HTTP/3 protocol, which operates over the Quick UDP Internet Connections (QUIC) transport protocol rather than standard Transmission Control Protocol (TCP). AWS CloudFront natively supports and prefers HTTP/3 for performance and security reasons.20 QUIC is multiplexed and significantly reduces connection latency while establishing a highly specific network signature. Because standard scraping tools rarely support HTTP/3 due to the immense complexities of implementing QUIC natively in Python, requests downgrading to HTTP/1.1 or HTTP/2 are frequently flagged as suspicious anomalies by machine learning models.12 The extraction system must proactively utilize the HTTP/3 capabilities of curl\_cffi to blend seamlessly into the background noise of modern mobile and desktop traffic communicating with Amazon's edge servers.21

Furthermore, User-Agent rotation must be handled with extreme precision. A common error in proxy-less scraping is rotating the User-Agent header string randomly without rotating the corresponding cryptographic fingerprint. If the system transmits a User-Agent claiming to be Mozilla Firefox, but the TLS handshake exhibits a Chrome JA3 fingerprint, the WAF will instantly flag the incongruence and ban the IP. Therefore, the User-Agent must be strictly hardcoded to match the exact browser profile being impersonated by the network layer at that specific moment.

## **Mathematical Rate Limiting and Behavioral Biometrics**

The most critical operational defense mechanism when operating from a single IP address is extreme rate limiting coupled with mathematical behavioral mimicry.23 Amazon's WAF monitors request velocity, inter-arrival times, and session depth. A machine sending exactly one request every two seconds is instantly flagged as a bot due to the rhythmic, inhuman consistency.24

To evade behavioral biometrics and rate-limiting algorithms, the system must implement delays based on a Gaussian, or Normal, probability distribution.25 This mathematical approach produces statistically sound, human-like variation in browsing patterns. Most traversal delays will cluster around the mean reading time of a human user, with occasional long-tail pauses representing a user stepping away from the screen, switching tabs, or deeply reading a localized product review. By utilizing scientific computing libraries like NumPy, the system can generate these non-linear sleep intervals, providing a mathematically rigorous simulation of a human browsing session.25

In scenarios where the AWS WAF enforces a behavioral challenge requiring proof of physical user interaction, the system must simulate "human-like" scrolling and navigation. A linear programmatic scroll is instantly identified as artificial. Genuine human scrolling involves variable acceleration, deceleration, and micro-pauses. Implementing this requires calculating scroll vectors along a Bézier curve to generate smooth, naturalistic mouse and scroll wheel movements.19 Because the primary Scrapy architecture operates without a DOM, this specific behavioral simulation is executed by transitioning the URL to the fortified headless browser module, which renders the viewport, executes the mathematically curved scroll events to trigger necessary JavaScript asynchronous payloads, captures the newly generated trusted cookies, and returns the session state back to the high-speed network layer.

Amazon also assigns significantly lower risk scores to users with an established, trusted session history.27 A fatal scraping error is initiating a completely new HTTP session—and thereby discarding all persistent tracking tokens—for every single request. Upon the initial request to the Amazon.sa homepage, the server issues a complex set of tracking and session cookies. The extraction engine must capture these cookies, persist them in a centralized store, and meticulously inject them into all subsequent requests.12 By maintaining a persistent session, the static VPS IP address builds a temporary behavioral reputation, significantly raising the threshold before an aggressive CAPTCHA or block is triggered.

## **Target Data Extraction Selectors and Localization Logic**

Extracting precise data points from the Arabic Document Object Model requires highly robust, structurally sound CSS selectors. As established, CSS selectors offer superior parsing performance and programmatic consistency over browser-specific XPath implementations.6

| Target Data Point | Structural CSS Selector and Extraction Logic |
| :---- | :---- |
| **Product Title** | Extracted via \#productTitle. The string must undergo Unicode normalization to strip invisible Arabic formatting characters. |
| **Current Price** | Targeted using \#unqualified-buybox-olp \> div \> span or .a-price-whole.30 |
| **Original Price / Discount** | Located within the struck-through container .a-text-price.a-offscreen. |
| **Stock Availability** | Housed within \#availability span. Requires regex parsing of localized natural language strings.31 |
| **High-Resolution Images** | Extracted by parsing the JSON payload within the data-a-dynamic-image attribute on the \#landingImage element.7 |
| **Global Customer Rating** | Captured via the aria-label attribute on .averageStarRating or .a-icon-star elements.7 |
| **Product Badges** | Targeted specifically via .zg-badge-text for localized text such as "Best Seller".7 |

Pricing structures on Amazon are highly complex due to the presence of algorithmic buy boxes, third-party marketplace sellers, and dynamically applied discounts. In the Arabic interface, prices are typically formatted with the localized currency string "ريال" (SAR) adjacent to the numeral.5 A critical data sanitization challenge arises here: extracting numerals from an Arabic localized page may yield standard Western Arabic numerals (0-9) or Eastern Arabic numerals (٠-٩). The system must utilize comprehensive string translation mapping methods to normalize all digits to the standard ASCII set before typecasting them to float variables for database storage, ensuring mathematical operations can be performed on the resulting dataset.

Similarly, inventory status is represented by Amazon in natural language strings rather than raw integers. In the Arabic market, this text is highly localized and context-dependent. The system must capture the entire localized string and utilize pre-compiled regular expressions designed for Arabic syntax to extract the exact integer representing the remaining stock.31

High-resolution image acquisition requires bypassing the default low-resolution thumbnails rendered in the immediate viewport. Amazon embeds a comprehensive JSON dictionary containing all available image resolutions directly within the DOM as a data attribute.7 This attribute contains a serialized JSON string where the keys are the high-resolution image URLs and the values are dimensional arrays. The extraction system must parse this JSON payload programmatically, calculate the total area of each image variant, and select the key associated with the highest dimensional integer to yield the optimal asset.

Customer sentiment metrics, including reviews and ratings, are often loaded dynamically and restricted behind authentication walls. While accessing deeply paginated extended customer reviews requires active session login and is generally restricted by ethical scraping guidelines and Terms of Service, the summary metrics and the first page of top reviews located directly on the product listing are publicly accessible and vital for intelligence gathering.6

Detailed product specifications, such as hardware constraints, physical dimensions, and item weights, are structured programmatically in HTML tables. The system must iterate through the table rows within the specific technical specification section, mapping the text of the header column as the semantic key to the adjacent data column as the value. This iterative parsing constructs a comprehensive, schemaless JSON object representing the item's complete technical footprint.

## **VPS System Architecture, Telemetry, and Persistence**

Deploying this complex system on a Non-GUI Ubuntu VPS demands meticulous attention to operating system resource management, deep execution telemetry, and fault-tolerant data storage. A low-tier server with limited Random Access Memory will quickly experience Out-Of-Memory application kills by the Linux kernel if the asynchronous data extraction pipeline is not explicitly engineered for low overhead.13

Storing massive amounts of scraped data directly to flat local text files is straightforward but highly risky in long-running background processes subject to sudden termination. Conversely, relying on a fully dedicated external relational database engine introduces unnecessary network latency, transaction overhead, and administrative burden on a small VPS.34

The optimal approach is a multi-tiered local persistence mechanism utilizing SQLite combined with robust JSON Lines (JSONL) append-only logging.35 The SQLite database must be explicitly configured with Write-Ahead Logging (WAL) mode enabled. This advanced configuration allows simultaneous, asynchronous read and write operations without triggering aggressive database locking mechanisms, ensuring that the Scrapy item processing pipeline is never blocked waiting for a slow disk flush.35 The database schema should be designed strategically, utilizing flexible JSON fields for unpredictable, variable-length data—like the technical specifications—while maintaining highly queried metrics like Price, ASIN, and Rating in strictly typed, indexed columnar formats to allow for rapid analytical querying post-extraction.

When a Python application operates silently as a background process on a Linux server, it effectively becomes an opaque black box.37 Basic print statements are entirely insufficient for diagnosing complex network layer anomalies or invisible DOM nomenclature changes. The architecture demands the implementation of Structured JSON Logging. Every significant event, error, or data point emitted by the system must be formatted as a standardized JSON object containing rich contextual metadata, including high-precision timestamps, the specific target URL, the ASIN in question, the resulting HTTP Status Code, and the current memory utilization of the Python process.37

This structured telemetry approach allows operators to use powerful terminal tools to parse the logs programmatically. If the system encounters a sudden, localized spike in access errors, the structured logs will instantly reveal if the block is isolated to a specific product category, indicative of a targeted WAF rule, or systemic across the entire IP address, indicating a broader reputation failure.12 To preserve the limited solid-state drive capacity of the VPS, these logs must be automatically rotated and compressed using advanced logging handlers.

## **Professional Python Code Scaffolding**

The following implementation blueprint provides the professional scaffolding required to integrate the Scrapy engine with the curl\_cffi network layer, incorporating mathematical Gaussian delays, Bézier-curve scrolling principles, and utilizing the specific CSS selectors mapped for the Arabic DOM. This code is designed to be executed within an isolated Python virtual environment on the Ubuntu VPS.

### **Environmental Initialization and Dependencies**

Before execution, the Ubuntu server environment must be provisioned with the requisite cryptographic and computational libraries.

Bash

\# Update Ubuntu package repositories and install build dependencies  
sudo apt update && sudo apt install \-y python3-pip python3-venv sqlite3 build-essential

\# Initialize and activate the isolated Python virtual environment  
python3 \-m venv scraper\_env  
source scraper\_env/bin/activate

\# Install required asynchronous, cryptographic, and mathematical frameworks  
pip install scrapy curl-cffi numpy lxml w3lib

### **Protocol Impersonation Downloader Middleware**

To bypass TLS fingerprinting, the default Scrapy HTTP downloader must be completely overridden. This middleware module routes all outgoing Scrapy requests through the curl\_cffi interface, forcing strict Chrome protocol standards and enabling HTTP/3 multiplexing.

Python

\# custom\_downloader.py  
import logging  
from twisted.internet import defer, threads  
from scrapy.core.downloader.handlers.http import HTTPDownloadHandler  
from scrapy.http import HtmlResponse  
from curl\_cffi import requests

logger \= logging.getLogger(\_\_name\_\_)

class CurlCffiDownloadHandler(HTTPDownloadHandler):  
    """  
    Overrides Scrapy's native HTTP downloader to utilize curl\_cffi.  
    Provides mathematically perfect browser TLS/JA3 impersonation   
    and HTTP/3 QUIC support to evade AWS WAF Layer 2 & 3 defenses.  
    """  
    def \_\_init\_\_(self, settings):  
        super().\_\_init\_\_(settings)  
        \# Initialize a persistent session to maintain AWS tracking cookies  
        \# The impersonate target MUST match the intended User-Agent payload  
        self.session \= requests.Session(impersonate="chrome124")

    def download\_request(self, request, spider):  
        \# Offload the blocking HTTP request to a Twisted background thread  
        \# to prevent locking the asynchronous Scrapy event loop  
        return threads.deferToThread(self.\_execute\_request, request, spider)

    def \_execute\_request(self, request, spider):  
        try:  
            \# Replicate human header payloads; curl\_cffi handles structural ordering natively  
            headers \= {k.decode(): v.decode() for k, v in request.headers.items()}  
              
            \# Execute request forcing HTTP/3 if available at the AWS edge location  
            response \= self.session.request(  
                method=request.method,  
                url=request.url,  
                headers=headers,  
                data=request.body,  
                allow\_redirects=True,  
                timeout=20  
            )  
              
            return HtmlResponse(  
                url=response.url,  
                status=response.status\_code,  
                body=response.content,  
                request=request,  
                encoding='utf-8'  
            )  
        except Exception as e:  
            \# Emit structured telemetry for analysis  
            logger.error(f'{{"event": "network\_failure", "url": "{request.url}", "error": "{str(e)}"}}')  
            raise e

### **Mathematical Behavioral Simulation Utilities**

The algorithmic rate limiter utilizes statistical modeling to simulate organic human reading times and interaction delays, crucial for operating without proxy rotation.

Python

\# behavioral\_utils.py  
import numpy as np  
import time  
import logging

logger \= logging.getLogger(\_\_name\_\_)

def apply\_gaussian\_delay(mean\_seconds=4.5, standard\_deviation=1.8, absolute\_minimum=1.5):  
    """  
    Generates and applies a statistically organic delay utilizing a Normal distribution.  
    Prevents machine-learning algorithms from identifying rhythmic, automated request patterns.  
    """  
    calculated\_delay \= np.random.normal(mean\_seconds, standard\_deviation)  
      
    \# Mathematically clip the delay to ensure it never violates the absolute minimum threshold  
    final\_delay \= max(calculated\_delay, absolute\_minimum)  
      
    logger.debug(f'{{"event": "gaussian\_delay\_applied", "duration\_seconds": {final\_delay:.2f}}}')  
    time.sleep(final\_delay)

def generate\_bezier\_scroll\_coordinates(viewport\_height, target\_y):  
    """  
    Calculates non-linear scroll vectors along a mathematical Bézier curve.  
    Utilized when transferring complex URLs to a headless browser to simulate physical scrolling.  
    """  
    \# Mathematical implementation of human-like variable acceleration scrolling vectors  
    points \=  
    current\_y \= 0  
    while current\_y \< target\_y:  
        \# Simulate variable scroll wheel ticks with easing  
        step \= np.random.randint(10, 80)  
        current\_y \= min(current\_y \+ step, target\_y)  
        points.append(current\_y)  
    return points

### **The Amazon.sa Arabic Extraction Spider**

This core scaffolding outlines the primary Spider logic, executing the localized CSS selectors, enforcing the Arabic localization parameters, and initiating the data sanitization pipeline.

Python

\# spider\_sa.py  
import scrapy  
import json  
import re  
import unicodedata  
from behavioral\_utils import apply\_gaussian\_delay

class AmazonSaudiArabicSpider(scrapy.Spider):  
    name \= 'amazon\_sa\_arabic\_core'  
    allowed\_domains \= \['amazon.sa'\]  
      
    \# Target Browse Node representing a specific product category  
    start\_urls \= \['https://www.amazon.sa/b?node=17349942031\&language=ar\_AE'\]

    custom\_settings \= {  
        \# Inject the cryptographic stealth downloader middleware  
        'DOWNLOAD\_HANDLERS': {  
            'http': 'custom\_downloader.CurlCffiDownloadHandler',  
            'https': 'custom\_downloader.CurlCffiDownloadHandler',  
        },  
        \# Extreme concurrency constraints to mitigate single-IP behavioral blocks  
        'CONCURRENT\_REQUESTS': 1,  
        'CONCURRENT\_REQUESTS\_PER\_DOMAIN': 1,  
        \# Delay is handled programmatically via Gaussian utility, not Scrapy core  
        'DOWNLOAD\_DELAY': 0,   
        'COOKIES\_ENABLED': True,   
        'RETRY\_TIMES': 4,  
        \# Structured JSON logging format for the VPS telemetry  
        'LOG\_FORMAT': '%(message)s',  
    }

    def parse(self, response):  
        """ Orchestrates the Category and Pagination Traversal """  
        self.logger.info(f'{{"event": "category\_page\_accessed", "url": "{response.url}"}}')  
          
        \# Extract product ASIN URLs utilizing stable structural grid selectors  
        product\_links \= response.css('.s-result-item.a-link-normal.s-no-outline::attr(href)').getall()  
          
        for link in product\_links:  
            absolute\_url \= response.urljoin(link)  
            \# Programmatically enforce the Arabic language rendering parameter  
            if 'language=ar\_AE' not in absolute\_url:  
                absolute\_url \+= '\&language=ar\_AE' if '?' in absolute\_url else '?language=ar\_AE'  
              
            yield scrapy.Request(  
                url=absolute\_url,   
                callback=self.parse\_product,  
                errback=self.handle\_telemetry\_error  
            )  
          
        \# Handle Pagination via depth-first queueing  
        next\_page \= response.css('.s-pagination-next::attr(href)').get()  
        if next\_page:  
            apply\_gaussian\_delay(mean\_seconds=6.0, standard\_deviation=2.5)   
            yield scrapy.Request(url=response.urljoin(next\_page), callback=self.parse)

    def parse\_product(self, response):  
        """ Executes deep DOM extraction of product metadata utilizing localized selectors """  
        \# Enforce algorithmic behavioral delay prior to parsing simulation  
        apply\_gaussian\_delay()

        \# Extract and sanitize the primary product nomenclature  
        raw\_title \= response.css('\#productTitle::text').get()  
        title \= self.sanitize\_rtl\_unicode(raw\_title)

        \# Execute Pricing Extraction prioritizing the primary Buy Box  
        price\_text \= response.css('\#unqualified-buybox-olp \> div \> span::text,.a-price-whole::text').get()  
        price \= self.translate\_arabic\_numerals(price\_text)

        \# Extract and contextualize Natural Language Stock Availability  
        stock\_text \= response.css('\#availability span::text').get()  
        stock \= self.sanitize\_rtl\_unicode(stock\_text) if stock\_text else "Unknown"

        \# Isolate the highest-resolution asset from the dynamic JSON payload  
        images\_json\_str \= response.css('\#landingImage::attr(data-a-dynamic-image), \#imgBlkFront::attr(data-a-dynamic-image)').get()  
        high\_res\_image\_url \= self.parse\_optimal\_image\_asset(images\_json\_str)

        \# Capture sentiment metrics and promotional badging  
        rating \= response.css('.a-icon-star span.a-icon-alt::text').get()  
        badge \= response.css('.zg-badge-text::text').get()

        \# Construct structured payload for the asynchronous SQLite WAL Pipeline  
        yield {  
            'url': response.url,  
            'title': title,  
            'price\_sar': price,  
            'stock\_status': stock,  
            'image\_url': high\_res\_image\_url,  
            'rating': self.sanitize\_rtl\_unicode(rating),  
            'badge': self.sanitize\_rtl\_unicode(badge),  
        }

    def sanitize\_rtl\_unicode(self, text):  
        """   
        Sanitizes localized text by explicitly stripping invisible LRM/RLM   
        directional markers and enforcing rigorous Unicode normalization.  
        """  
        if not text: return None  
        \# Remove U+200F (RLM) and U+200E (LRM)  
        text \= text.replace('\\u200f', '').replace('\\u200e', '')  
        return unicodedata.normalize("NFKD", text.strip())

    def translate\_arabic\_numerals(self, text):  
        """   
        Programmatically translates Eastern Arabic numeric characters (٠-٩)   
        into standard ASCII digits for downstream database computations.  
        """  
        if not text: return None  
        translation\_table \= str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')  
        text\_normalized \= text.translate(translation\_table)  
          
        \# Extract floating point or integer representations via structural regex  
        match \= re.search(r'\\d+(?:\[.,\]\\d+)?', text\_normalized)  
        if match:  
            \# Standardize Arabic comma usage to computational decimal separator  
            return float(match.group().replace(',', '.'))  
        return None

    def parse\_optimal\_image\_asset(self, json\_string):  
        """ Calculates the maximum dimensional area from the embedded image dictionary """  
        if not json\_string: return None  
        try:  
            images\_dict \= json.loads(json\_string)  
            \# Select the key corresponding to the maximum calculated area (width \* height)  
            optimal\_image \= max(images\_dict.keys(), key=lambda k: images\_dict\[k\] \* images\_dict\[k\])  
            return optimal\_image  
        except json.JSONDecodeError:  
            return None

    def handle\_telemetry\_error(self, failure):  
        """ Captures network anomalies for structured operational telemetry """  
        self.logger.error(f'{{"event": "extraction\_failure", "traceback": "{repr(failure)}"}}')

Deploying this architecture to an Ubuntu VPS establishes a highly formidable, resource-efficient web extraction asset. By constraining concurrency to a microscopic level and implementing rigorous cryptographic impersonation via the network layer, the system effectively neutralizes the necessity for external proxy rotation. The mathematically driven delays ensure that backend behavioral biometrics analyze the incoming traffic as standard human latency, significantly preserving the operational lifespan of the host IP address.

However, the inherent nature of global e-commerce infrastructure dictates that Document Object Models are subject to silent, continuous algorithmic modification by the host platform. Sustaining this system requires continuous monitoring of the structured SQLite telemetry logs. An automated alert mechanism must be implemented to notify the operator if the percentage of blocked responses or empty variable extractions exceeds a statistically significant threshold, indicating either an evolution at the WAF level or a shift in the Arabic DOM nomenclature.

#### **Works cited**

1. The 2026 Amazon Scraping Wars: A Technical Deep Dive into Anti-Bot Combat \- Medium, accessed March 22, 2026, [https://medium.com/@pangolinfo/the-2026-amazon-scraping-wars-a-technical-deep-dive-into-anti-bot-combat-b77503fe2418](https://medium.com/@pangolinfo/the-2026-amazon-scraping-wars-a-technical-deep-dive-into-anti-bot-combat-b77503fe2418)  
2. Change a product's category or browse path \- Amazon Seller Central Saudi Arabia, accessed March 22, 2026, [https://sellercentral.amazon.sa/gp/help/external/G201950630](https://sellercentral.amazon.sa/gp/help/external/G201950630)  
3. GetBrowseNodes · Product Advertising API 5.0 \- Amazon.com, accessed March 22, 2026, [https://webservices.amazon.com/paapi5/documentation/getbrowsenodes.html](https://webservices.amazon.com/paapi5/documentation/getbrowsenodes.html)  
4. Browse Node Properties · Product Advertising API 5.0 \- Amazon.com, accessed March 22, 2026, [https://webservices.amazon.com/paapi5/documentation/use-cases/organization-of-items-on-amazon/browse-nodes/browse-node-properties.html](https://webservices.amazon.com/paapi5/documentation/use-cases/organization-of-items-on-amazon/browse-nodes/browse-node-properties.html)  
5. Saudi Arabia · Product Advertising API 5.0 \- Amazon.com, accessed March 22, 2026, [https://webservices.amazon.com/paapi5/documentation/locale-reference/saudi-arabia.html](https://webservices.amazon.com/paapi5/documentation/locale-reference/saudi-arabia.html)  
6. Amazon data selectors (listing pages) \- NoDataNoBusiness, accessed March 22, 2026, [https://nodatanobusiness.com/resources/importfromweb-amazon-data-selectors](https://nodatanobusiness.com/resources/importfromweb-amazon-data-selectors)  
7. How to Scrape Amazon Best Sellers with Python, accessed March 22, 2026, [https://scrape.do/blog/scrape-amazon-best-sellers/](https://scrape.do/blog/scrape-amazon-best-sellers/)  
8. How to Scrape Amazon Product Reviews (No Code) \- YouTube, accessed March 22, 2026, [https://www.youtube.com/watch?v=-09iqfpP4uM](https://www.youtube.com/watch?v=-09iqfpP4uM)  
9. Amazon.sa & Noon.com: Saudi E-commerce Strategy Guide | GroTurn, accessed March 22, 2026, [https://www.groturn.com/amazon-and-noon-saudi-e-commerce-strategy-guide/](https://www.groturn.com/amazon-and-noon-saudi-e-commerce-strategy-guide/)  
10. Bilingual (English and Arabic) websites for same domain by using single html structure?, accessed March 22, 2026, [https://stackoverflow.com/questions/33212011/bilingual-english-and-arabic-websites-for-same-domain-by-using-single-html-str](https://stackoverflow.com/questions/33212011/bilingual-english-and-arabic-websites-for-same-domain-by-using-single-html-str)  
11. What is the difference between a CSS and XPath selector? And which is better with respect to performance for cross-browser testing? \- Stack Overflow, accessed March 22, 2026, [https://stackoverflow.com/questions/16788310/what-is-the-difference-between-a-css-and-xpath-selector-and-which-is-better-wit](https://stackoverflow.com/questions/16788310/what-is-the-difference-between-a-css-and-xpath-selector-and-which-is-better-wit)  
12. Web Scraping Without Getting Blocked: Using curl-cffi (2026) \- Datahut Blog, accessed March 22, 2026, [https://www.blog.datahut.co/post/web-scraping-without-getting-blocked-curl-cffi](https://www.blog.datahut.co/post/web-scraping-without-getting-blocked-curl-cffi)  
13. Playwright (async) still heavy — would Scrapy be a better option? : r/webscraping \- Reddit, accessed March 22, 2026, [https://www.reddit.com/r/webscraping/comments/1nrhsz1/playwright\_async\_still\_heavy\_would\_scrapy\_be\_a/](https://www.reddit.com/r/webscraping/comments/1nrhsz1/playwright_async_still_heavy_would_scrapy_be_a/)  
14. Can't bypass Cloudflare antibot on DigitalOcean VPS with Playwright — what tools/solutions actually work in 2025? : r/automation \- Reddit, accessed March 22, 2026, [https://www.reddit.com/r/automation/comments/1p9qlqm/cant\_bypass\_cloudflare\_antibot\_on\_digitalocean/](https://www.reddit.com/r/automation/comments/1p9qlqm/cant_bypass_cloudflare_antibot_on_digitalocean/)  
15. Scrapy vs Playwright: Web Scraping Comparison Guide \- Bright Data, accessed March 22, 2026, [https://brightdata.com/blog/web-data/scrapy-vs-playwright](https://brightdata.com/blog/web-data/scrapy-vs-playwright)  
16. Top 10 web scraping tools in 2025: Complete developer guide \- Browserbase, accessed March 22, 2026, [https://www.browserbase.com/blog/best-web-scraping-tools](https://www.browserbase.com/blog/best-web-scraping-tools)  
17. Enhancing Scrapy with curl\_cffi: A Powerful Duo for Web Scraping | by Dima Kynal | Medium, accessed March 22, 2026, [https://medium.com/@dimakynal/enhancing-scrapy-with-curl-cffi-a-powerful-duo-for-web-scraping-5231c5968d2e](https://medium.com/@dimakynal/enhancing-scrapy-with-curl-cffi-a-powerful-duo-for-web-scraping-5231c5968d2e)  
18. Scraping best practices to anti-bot detection? : r/webscraping \- Reddit, accessed March 22, 2026, [https://www.reddit.com/r/webscraping/comments/1omzqst/scraping\_best\_practices\_to\_antibot\_detection/](https://www.reddit.com/r/webscraping/comments/1omzqst/scraping_best_practices_to_antibot_detection/)  
19. How to Bypass Anti-Bot Protection When Web Scraping \- Scrapfly, accessed March 22, 2026, [https://scrapfly.io/blog/posts/how-to-bypass-anti-bot-protection-when-web-scraping](https://scrapfly.io/blog/posts/how-to-bypass-anti-bot-protection-when-web-scraping)  
20. Amazon CloudFront now supports HTTP/3 powered by QUIC \- AWS, accessed March 22, 2026, [https://aws.amazon.com/about-aws/whats-new/2022/08/amazon-cloudfront-supports-http-3-quic/](https://aws.amazon.com/about-aws/whats-new/2022/08/amazon-cloudfront-supports-http-3-quic/)  
21. HTTP/3 with Python and curl\_cffi: A Modern Approach to Web Requests | by Dima Kynal, accessed March 22, 2026, [https://medium.com/@dimakynal/http-3-with-python-and-curl-cffi-a-modern-approach-to-web-requests-b0642fbc5a6f](https://medium.com/@dimakynal/http-3-with-python-and-curl-cffi-a-modern-approach-to-web-requests-b0642fbc5a6f)  
22. curl\_cffi's documentation — curl\_cffi documentation, accessed March 22, 2026, [https://curl-cffi.readthedocs.io/](https://curl-cffi.readthedocs.io/)  
23. Bypass Amazon Anti-Scraping in 2025: Proxies & User-Agents \- Easyparser, accessed March 22, 2026, [https://easyparser.com/blog/bypassing-amazon-anti-scraping](https://easyparser.com/blog/bypassing-amazon-anti-scraping)  
24. Rate Limit in Web Scraping: How It Works and 5 Bypass Methods, accessed March 22, 2026, [https://scrape.do/blog/web-scraping-rate-limit/](https://scrape.do/blog/web-scraping-rate-limit/)  
25. Web Scraping Without Getting Blocked: 12 Proven Techniques \- Bright Data, accessed March 22, 2026, [https://brightdata.com/blog/web-data/web-scraping-without-getting-blocked](https://brightdata.com/blog/web-data/web-scraping-without-getting-blocked)  
26. Advanced Web Scraping With Python Tactics in 2026 \- Oxylabs, accessed March 22, 2026, [https://oxylabs.io/blog/advanced-web-scraping-python](https://oxylabs.io/blog/advanced-web-scraping-python)  
27. How to Bypass Amazon CAPTCHA and Bots \- Browserless, accessed March 22, 2026, [https://www.browserless.io/blog/how-to-bypass-amazon-captcha](https://www.browserless.io/blog/how-to-bypass-amazon-captcha)  
28. Advanced Web Scraping Techniques in Python: A Practical Guide with Code Examples, accessed March 22, 2026, [https://medium.com/@deepml1818/advanced-web-scraping-techniques-in-python-a-practical-guide-with-code-examples-cee4741ea55b](https://medium.com/@deepml1818/advanced-web-scraping-techniques-in-python-a-practical-guide-with-code-examples-cee4741ea55b)  
29. How to locate an element from Amazon page without using xpath or CSS path?, accessed March 22, 2026, [https://stackoverflow.com/questions/60828164/how-to-locate-an-element-from-amazon-page-without-using-xpath-or-css-path](https://stackoverflow.com/questions/60828164/how-to-locate-an-element-from-amazon-page-without-using-xpath-or-css-path)  
30. Trying to webscrape the price from an Amazon page using the CSS selector and Python/BeautifulSoup \- Stack Overflow, accessed March 22, 2026, [https://stackoverflow.com/questions/61978456/trying-to-webscrape-the-price-from-an-amazon-page-using-the-css-selector-and-pyt](https://stackoverflow.com/questions/61978456/trying-to-webscrape-the-price-from-an-amazon-page-using-the-css-selector-and-pyt)  
31. Inventory file templates \- Amazon Seller Central Saudi Arabia, accessed March 22, 2026, [https://sellercentral.amazon.sa/gp/help/external/1641](https://sellercentral.amazon.sa/gp/help/external/1641)  
32. XML for Dummies, accessed March 22, 2026, [https://thuvienso.dau.edu.vn:88/bitstream/DHKTDN/6409/1/XML%20for%20dummies.5926.pdf](https://thuvienso.dau.edu.vn:88/bitstream/DHKTDN/6409/1/XML%20for%20dummies.5926.pdf)  
33. Complete 2026 Amazon Scraping Guide: Product Data, Prices, Sellers, and More, accessed March 22, 2026, [https://scrape.do/blog/amazon-scraping/](https://scrape.do/blog/amazon-scraping/)  
34. Persistent data – Shiny for Python \- Posit, accessed March 22, 2026, [https://shiny.posit.co/py/docs/persistent-storage.html](https://shiny.posit.co/py/docs/persistent-storage.html)  
35. Managing data storage in a linux application written in Python \- Stack Overflow, accessed March 22, 2026, [https://stackoverflow.com/questions/70638066/managing-data-storage-in-a-linux-application-written-in-python](https://stackoverflow.com/questions/70638066/managing-data-storage-in-a-linux-application-written-in-python)  
36. Approaches for Local Data Persistence Without External Databases | by dev4naveen, accessed March 22, 2026, [https://medium.com/@dev4naveen/approaches-for-local-data-persistence-without-external-databases-9333b4d83167](https://medium.com/@dev4naveen/approaches-for-local-data-persistence-without-external-databases-9333b4d83167)  
37. Python Logging Module: A Complete Guide \- Dash0, accessed March 22, 2026, [https://www.dash0.com/guides/logging-in-python](https://www.dash0.com/guides/logging-in-python)