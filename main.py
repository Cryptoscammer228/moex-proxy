from fastapi import FastAPI, HTTPException
import httpx

app = FastAPI()

@app.get("/stock/{ticker}")
async def get_stock_price(ticker: str):
    # Формируем запрос к официальному API MOEX
    url = f"https://iss.moex.com/iss/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.json?iss.meta=off&iss.only=marketdata&marketdata.columns=LAST"
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, timeout=10.0)
            response.raise_for_status()
            data = response.json()
            
            # Извлекаем цену из ответа
            price = data['marketdata']['data'][0][0]
            if price is None:
                # Если торги не идут, можно попробовать взять цену закрытия (PREVPRICE)
                # Для простоты в этом примере мы просто возвращаем ошибку, если LAST нет
                raise HTTPException(status_code=404, detail="Price not found")
            
            return {"ticker": ticker.upper(), "price": price}
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail="Error from MOEX API")
        except Exception:
            raise HTTPException(status_code=500, detail="Internal server error")

# Этот блок нужен для запуска сервера локально, на Render он не обязателен
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
