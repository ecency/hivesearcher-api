# eSearch-api

# Installing

Clone repo `git clone https://github.com/esteemapp/esearch-api && cd esearch-api`

Create virtualenv on root path of project. `virtualenv -p python3 venv` And activate it `source venv/bin/activate`

Install python requirements from requirements.txt `pip install -r requirements.txt`

Make a copy from config.ini.example as config.ini `cp config.ini.example config.ini` and configure its content

Make a copy from tokens.json.example as tokens.json `cp tokens.json.example tokens.json` and add auth tokens

#### Running 

Run `python run.py api` to start development server. 

There is gunicorn init file for production env under script/api-run.


### Testing

Run `python run.py test` to start testing.


## Api Usage

### /search Endpoint [POST]


#### Authentication

Auth token must be passed with Authentication header.

#### Fields

**q** Search query body string. Maximum 100 chars. Cannot be empty. 

**sort** popularity, newest OR relevance. Default relevance.

**scroll_id**  Allows scroll down inside results. 


#### Response 

Result page size is 20 records. If query result less then page size (20) then no scroll_id returned. It means end of pagination.

Here is a sample response:

```
{
    "took": 0.095, 
    "hits": 35,
    "results": [
        {
            "id": 58446406,
            "author": "dunsky",
            "permlink": "esteem-surfer-post-footers-designs-fc548f5926431est",
            "category": "illustration",
            "children": 39,
            "author_rep": 67.16,
            "title": "eSteem Surfer Post Footer Designs",
            "title_marked": "eSteem <mark>Surfer</mark> Post Footer Designs",
            "body": "![gj8wgeyect.png](https://img.esteem.ws/gj8wgeyect.png)\n\nJust done it for all of you who are using **[eSteem Surfer](https://esteem.app)** and who loves this Steem blockchain client for Mac/Windows/Linux as I do. If you wish to spread the love, you can use any of this images in your post footer.\n\n![384qicltc4.png](https://img.esteem.ws/384qicltc4.png)\n\nAll illustrations and designs in this post are made by myself. I will not provide any proof of work because my blog would speak about it anyway.\n\n### <center>Post footers</center>\n\nTo use any of these footers, just copy the code and paste it into editor field at the end of your post.\n\n[![Posted using eSteem Surfer](https://img.esteem.ws/dfp8xpy3kk.png)](https://esteem.app)\n```\n[![Posted using eSteem Surfer](https://img.esteem.ws/dfp8xpy3kk.png)](https://esteem.app)\n```\n\n[![Posted with eSteem](https://img.esteem.ws/8q8y2z48x6.png)\n](https://esteem.app)\n\n```\n[![Posted with eSteem](https://img.esteem.ws/8q8y2z48x6.png)\n](https://esteem.app)\n```\n\n<hr>\n\n[![Posted using eSteem Surfer](https://img.esteem.ws/nmkxkhggj1.png)](https://esteem.app)\n```\n[![Posted using eSteem Surfer](https://img.esteem.ws/nmkxkhggj1.png)](https://esteem.app)\n```\n\n[![Posted with eSteem](https://img.esteem.ws/1ynfdzvlmd.png)](https://esteem.app)\n\n```\n[![Posted with eSteem](https://img.esteem.ws/1ynfdzvlmd.png)](https://esteem.app)\n```\n\n<hr>\n\n[![Posted using eSteem Surfer](https://img.esteem.ws/vn6k8hwwl7.png)](https://esteem.app)\n```\n[![Posted using eSteem Surfer](https://img.esteem.ws/vn6k8hwwl7.png)](https://esteem.app)\n```\n<hr>\n\n[![Posted using eSteem Surfer](https://img.esteem.ws/jj27sabsgp.png)](https://esteem.app)\n```\n[![Posted using eSteem Surfer](https://img.esteem.ws/jj27sabsgp.png)](https://esteem.app)\n```\n<hr>\n\n[![eSteem Curators](https://img.esteem.ws/s4lwmoxv65.png)](https://esteem.app)\n\n```\n[![eSteem Curators](https://img.esteem.ws/s4lwmoxv65.png)](https://esteem.app)\n```\n\n[![eSteem Curators](https://img.esteem.ws/9lk2puivgm.png)](https://esteem.app)\n\n```\n[![eSteem Curators](https://img.esteem.ws/9lk2puivgm.png)](https://esteem.app)\n```\n<hr>\n\n[![Vote for @good-karma witness](https://img.esteem.ws/w0cc2ncql3.png)](https://steemit.com/~witnesses)\n\n```\n[![Vote for @good-karma witness](https://img.esteem.ws/w0cc2ncql3.png)](https://steemit.com/~witnesses)\n```\n\n[![Vote for @good-karma witness](https://img.esteem.ws/28m3yl1gfn.png)](https://steemit.com/~witnesses)\n\n```\n[![Vote for @good-karma witness](https://img.esteem.ws/28m3yl1gfn.png)](https://steemit.com/~witnesses)\n```\n\n![eSteem Line](https://img.esteem.ws/6uq66a9wam.png)\n<center>Posted using [**`eSteem Surfer`**](https://esteem.app)\neSteem product lead & illustrator **Fil Dunsky**\nportfolio at <a href='https://www.behance.net/dunsky'>`dunsky.ru`</a></center>\n\n![Thank you for Upvote by @dunsky](https://img.esteem.ws/tsg1qqbmst.png)",
            "body_marked": "[Vote for @good-karma witness](https://img.esteem.ws/28m3yl1gfn.png)](https://steemit.com/~witnesses)\n\n\n\nPosted using &lt;code&gt;eSteem <mark>Surfer</mark>&lt;/code&gt;\neSteem product lead &amp; illustrator Fil <mark>Dunsky</mark>",
            "img_url": "https://img.esteem.ws/gj8wgeyect.png",
            "payout": 10.982,
            "total_votes": 188,
            "up_votes": 188,
            "created_at": "2018-08-01T19:58:03+00:00",
            "tags": [
                "illustration",
                "design",
                "esteem-university",
                "blog",
                "utopian-io"
            ],
            "app": "esteem/1.0.11-surfer"
        },
        {
            "id": 49891051,
            "author": "dunsky",
            "permlink": "esteem-surfer-review",
            "category": "esteem",
            "children": 18,
            "author_rep": 67.04,
            "title": "eSteem Surfer Review",
            "title_marked": "eSteem <mark>Surfer</mark> Review",
            "body": "Just realised that probably I was the first one except of two devs who had an ability to test this application out. Finally we have both Mobile and Desktop clients for Steem blogging! And both are really handy.\n\n![08.png](https://steemitimages.com/DQmSWTEfMtGkvepG7wNT9XHxgtC3omU5XanHZ9xFKsfP8hU/08.png)\n\nI am not the developer. I am drawing some things and creating designs mostly for [eSteem project](https://esteem.app) here on blockchain. But was lucky enough to get my hands on **eSteem Surfer** closed alfa prerelease starting from **0.0.0** versions with an ability to pull from closed git anytime to have the most fresh fixes and new features daily.\n\n**eSteem Surfer** is a desktop client for Steem blockchain. In other words you can get access to your Steemit blog via eSteem application. There is a [mobile version](https://esteem.app) and now there is a desktop one. It's cross platform so you can use it on Windows, Mac OS or any type of Linux.\n\n![01.png](https://steemitimages.com/DQmfDR6BPLpJ6dm9pHc5b74s9qx5g5gVSpHKCiSpjbDXWDV/01.png)\n\nI was testing it heavily for about a week or so and I would say even in **0.0.1** version everything I used daily for posting, commenting, reading replies, claiming rewards and browsing my friends feed or trending was there and was working fine. With even more handy features so **it is much better than using Steemit.com for me now**.\n\n**1.0.0** released recently with bug fixes and lot's of additions. That post was trending so you might seen it.\n\n### Best thing I love in eSteem Surfer\nIt is really much faster than the website. Commenting is faster. Post creating is faster and more handy. Even upvoting is faster. So it gives me the feeling I am using something similar to what I am expecting from Steemit site but on another level. More crisp.\n\n![06.png](https://steemitimages.com/DQmNmPm66UYEYASs6HvAuxjj5McDKi9kA6g2auQTBMajoYP/06.png)\n\n### Most useful cross-device sync options\n\n* Drafts\n* Bookmarks\n* Favorites\n\nI really love the **Drafts** sync option. Finally I can start writing my post with eSteem Surfer on my PC, prepare and upload all the images and then continue on the go with eSteem Mobile. Or vice versa. It's synced automatically. Really handy!\n\nSometimes I am watching a post comments for that I am adding the post to **Bookmarks** inside the eSteem application. This is also synced across all my devices.\n\n**Favorites** is another great option for me. When you are following a lot of people but you really doesn't want to miss some of your special friends you could add quick links to their profiles on eSteem. This list is private so nobody will know your special choice unless you want.\n\n![05.png](https://steemitimages.com/DQmYqs8pgNpZE4H14D6FkK85v8qQksoC3dk4thQw4PSydLy/05.png)\n\n### My expectations for future releases\n- **Voting power**: display with the time left to recharge\n- **Inbox**: Fetch and show full comment texts in Reply section (rather than 2 lines now). Maybe up to 50 lines? So it would be like an email inbox where you can read all the comments out without opening the post to reveal the whole text. With quick reply out there.\n- **Separate Feed for Favorites**\n- All types of events notifications together in one place. The united Activities (All sorting).\n* **Nearest posts payouts** similar to steemworld.org\n* **Followers stats**: how many of them are gained, how many unfollow today/week/month\n- Some post/comment writing and preview formatting tweaks similar to Hackmd.io\n- System **Notifications** for comments, replies and stuff.\n- ~~Night Mode~~\n\n![04.png](https://steemitimages.com/DQmRsBajSrJD1WpJtR13My4vWATjZmdzRpaA8dodUEEjMiX/04.png)\n\n### My Conclusion\nApplication is developing and growing really fast. It looks like I am watching how the house is building in a fast forward regime. I guess it's because @good-karma have gained big experience creating Steem apps already with [eSteem Mobile](https://esteem.app) so using eSteem Mobile code base or API might do the Surfer quick start? Plus because there are two developers for that project now? Maybe desktop applications is easier to build in comparance to mobile?\n\n![03.png](https://steemitimages.com/DQmdaEnNypRZtVTXN5RdR8RnuHaMBZKdAgxfTAtG28tQGja/03.png)\n\n**eSteem Surfer** is the example of how I would love to see new eSteem Mobile version growth. Fast, clean and stable. Adding new handy features daily.\n\nHave you tried the app family? Do you like it? Let me know your thoughts. This is really important for development progress.\n\nP.S. [Download from Github](https://github.com/eSteemApp/esteem-surfer/releases/tag/1.0.0).\n\n----------\n\n<center>freelance illustrator **Fil Dunsky**\n<a href='https://www.behance.net/dunsky'>`Portfolio`</a> | <a href='https://www.instagram.com/fil_dunsky/'>`Instagram`</a> | <a href='https://be.net/dunsky'>`Behance`</a></center>",
            "body_marked": "freelance illustrator Fil <mark>Dunsky</mark>\nPortfolio | Instagram | Behance",
            "img_url": "https://steemitimages.com/DQmSWTEfMtGkvepG7wNT9XHxgtC3omU5XanHZ9xFKsfP8hU/08.png",
            "payout": 86.471,
            "total_votes": 115,
            "up_votes": 115,
            "created_at": "2018-05-23T09:21:12+00:00",
            "tags": [
                "esteem",
                "review",
                "steem",
                "art",
                "sndbox"
            ],
            "app": "steemit/0.1"
        }
    ],
    "scroll_id": "DnF1ZXJ5VGhlbkZldGNoBQAAAAAAAEQ9FmY4TUc4Mlc2VGlxcnBZaFRNZkRlMlEAAAAAAABEPhZmRGlDMXVCT1NSdXRqQUdtbEk1bERnAAAAAAAARD4WZjhNRzgyVzZUaXFycFloVE1mRGUyUQAAAAAAAEQ8FmY4TUc4Mlc2VGlxcnBZaFRNZkRlMlEAAAAAAABEPxZmRGlDMXVCT1NSdXRqQUdtbEk1bERn"
}
```

### Javascript example 

```
const url = 'https://api.search.esteem.app/search';
const token = '...'
const data = {q: 'esteem'};

fetch(url, {
  method: 'POST', 
  body: JSON.stringify(data),
  headers:{
    'Content-Type': 'application/json',
    'Authorization': token
  }
}).then((resp)=>{
   
})

```

### Python example

```
import requests
import pprint
import json


url = 'https://api.search.esteem.app/search'
data = {'q': 'esteem'};
headers = {'Content-Type': 'application/json', 'Authorization': '..'}

resp = requests.post(url, json=json.dumps(data), headers=headers)

pprint.pprint(resp.json())
```

### Curl example 

```

curl -d '{"q":"esteem"}' -H "Content-Type: application/json" -H "Authorization: ..." -X POST https://api.search.esteem.app/search

```