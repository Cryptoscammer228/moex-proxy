from fastapi import FastAPI, HTTPException
import httpx

app = FastAPI()

@app.get("/")
async def root():
    return {"status": "ok", "message": "MOEX proxy is running"}

@app.get("/stock/{ticker}")
async def get_stock_price(ticker: str):
    ticker = ticker.upper()
    
    async with httpx.AsyncClient(verify=False) as client:
        # Запрос 1: Пытаемся получить данные из блока marketdata
        url_market = (
            f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/"
            f"securities/{ticker}.json?iss.meta=off&iss.only=marketdata"
            f"&marketdata.columns=LAST,MARKETPRICE,WAPRICE,PREVPRICE"
        )
        
        try:
            res_market = await client.get(url_market, timeout=10.0)
            res_market.raise_for_status()
            data_market = res_market.json()
            rows = data_market.get('marketdata', {}).get('data', [])
            
            if rows and len(rows[0]) >= 4:
                last_price, market_price, wap_price, prev_price = rows[0]
                price = last_price or market_price or wap_price or prev_price
                if price is not None:
                    return {"ticker": ticker, "price": price}
        except Exception:
            pass # Если первый запрос не удался, молча идем дальше

        # Запрос 2 (Резервный): Берем цену закрытия из блока securities
        url_sec = (
            f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/"
            f"securities/{ticker}.json?iss.meta=off&iss.only=securities"
            f"&securities.columns=PREVPRICE"
        )
        
        try:
            res_sec = await client.get(url_sec, timeout=10.0)
            res_sec.raise_for_status()
            data_sec = res_sec.json()
            sec_rows = data_sec.get('securities', {}).get('data', [])
            
            if sec_rows and len(sec_rows[0]) >= 1:
                prev_price = sec_rows[0][0]
                if prev_price is not None:
                    return {"ticker": ticker, "price": prev_price}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Ошибка резервного запроса: {str(e)}")

        # Если оба запроса не дали результата
        raise HTTPException(
            status_code=404, 
            detail=f"Не удалось получить цену для {ticker}. Возможно, тикер неверный или торги не идут."
        )
