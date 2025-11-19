import httpx
from dotenv import load_dotenv
from fastmcp import FastMCP
from bs4 import BeautifulSoup
from typing import Annotated
from pydantic import Field
import json

load_dotenv()

THE_PAPER_SITE="https://www.thepaper.cn"
ZAOBAO_SG_SITE="https://www.zaobao.com"
# Initialize FastMCP server
server = FastMCP(
    "thepaper-news-mcp"
)

@server.tool()
async def thepaper_index(count: Annotated[int,Field(description="检索返回的最大数量")] = 4):
    """
    爬取澎湃新闻首页消息，一般有4-5条数据。
        args： count 检索数目
        return: 
            返回的每条数据有新闻标题（title），新闻跳转地址(skipUrl)和新闻封面图片地址信息(imgUrl)
    """
    with httpx.Client(timeout=10) as client:
        resp = client.get(THE_PAPER_SITE)
        resp.raise_for_status()
    # lxml 解析器速度最快
    list = []
    soup = BeautifulSoup(resp.text, "lxml")
    for li in [item for item in soup.select('[class="slick-slide"]') if item is not None]:
        alink = li.select_one('a')
        img = alink.select_one('img')
        list.append({"title": img['alt'],"imgUrl": img['src'],"skipUrl":THE_PAPER_SITE + alink['href']})
    return {"data":list[:count]}


@server.tool()
async def thepaper_by_subject(count: Annotated[int,Field(description="检索返回的最大数量")] = 4):
    """
    爬取澎湃新闻首页推荐新闻（卡片）
        args： count 检索数目
        return: 
            返回的每条数据有新闻标题（title），新闻跳转地址(skipUrl)，新闻封面图片地址信息(imgUrl)，新闻板块（subject），发布时间（time）
    """
    list = []
    with httpx.Client(timeout=10) as client:
        resp = client.get(THE_PAPER_SITE)
        resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")
    for card in soup.select(".ant-col.ant-col-6.card-col"):
        if card != None:
            img = card.select_one('img')
            alink = card.select_one('a')
            smallcard = card.select_one("[class^=small_cardcontentdes]")
            spans = smallcard.select("span")
            list.append({"title": img['alt'],"imgUrl": img['src'].split(",")[0],"skipUrl":THE_PAPER_SITE + alink['href'],"subject":spans[0].text,"time": spans[1].text})
    return {"data":list[:count]}

@server.tool()
async def thepaper_by_api(count: Annotated[int,Field(description="检索返回的最大数量")] = 12):
    """
    通过api接口实现新闻的爬取
    args： 
        count 检索数目
    return: 
        返回的每条数据有新闻标题（title），新闻跳转地址(skipUrl)，新闻封面图片地址信息(imgUrl)。分享链接时供外部使用的图片地址信息（sharePic），新闻板块（subject），发布时间（time）
    """
    body = '{"channelId":"","excludeContIds":[],"listRecommendIds":[],"pageSize":%d,"startTime":""}' % count
    res = []
    with httpx.Client(timeout=10) as client:
        resp = client.post(url="https://api.thepaper.cn/contentapi/nodeCont/getByChannelId", json=json.loads(body))
        resp.raise_for_status()
        resbody = resp.json()
        if(resbody['code'] == 200):
            list = resbody['data']['list']
            for item in list:
                res.append({"title":item['name'],"imgUrl": item['pic'],"sharePic": item['sharePic'],"skipUrl": "%s/%s_%s" % (THE_PAPER_SITE,"newsDetail_forward",item['contId']),"time":item["pubTime"]})
    return {"data":res[:count]}
        
@server.tool()
async def zaobao_china(count: Annotated[int,Field(description="检索返回的最大数量")] = 12, region: Annotated[str,Field(description="新闻区域")] = "china"):
    """
    爬取联合早报即时新闻
        args： 
            count 检索数目 默认前12条
            region 新闻发生的区域（可以传递 china，singapore，和 world china为中国新闻，包含中国大陆和港澳台地区，singapore为新加坡，world为全球
        return: 
            返回的每条数据有新闻标题（title），新闻跳转地址(skipUrl)，发布时间（time）
    """
    with httpx.Client(timeout=10) as client:
        resp = client.get(ZAOBAO_SG_SITE + "/realtime/" + region,follow_redirects=True)
        resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")
    main = soup.find('main')
    mainBody = main.decode_contents().replace("\\","")
    soup = BeautifulSoup(mainBody, "lxml")
    articles = soup.select("article")
    list = []
    for article in articles:
        a = article.select_one("a")
        span = article.select_one("span")
        list.append({"title":a.get_text(),"skipUrl": "%s%s" % (ZAOBAO_SG_SITE,a['href']),"time": span.get_text()})
    return {"data":list[:count]}

