// Start: wire the shell, let every part register its boards and views, then follow the address.
import { initInfo } from "./util.js";
import { initShell } from "./shell.js";
import { startRouter } from "./router.js";
import { initSwipe } from "./swipe.js";
import { initTickers } from "./tickers.js";
import { initDesk } from "./desk.js";
import { initHours } from "./hours.js";
import { initMarketView } from "./market-view.js";
import { initMarketsBoard } from "./markets-board.js";
import { initMarketList } from "./market-list.js";
import { initVolatility } from "./volatility-view.js";
import { initReadings } from "./readings-view.js";
import { initSectors } from "./sectors-view.js";
import { initSector } from "./sector-view.js";
import { initStock } from "./stock-view.js";
import { initRotation } from "./rotation-view.js";
import { initResearchBoard } from "./research-board.js";
import { initLeaderboard } from "./leaderboard-view.js";
import { initStrategy } from "./strategy-view.js";
import { initLog } from "./log-view.js";
import { initMap } from "./map-view.js";
import { initCorrelation } from "./correlation-view.js";
import { initIdeas } from "./ideas-view.js";
import { initFindings } from "./findings-view.js";
import { initPaperBoard } from "./paper-board.js";
import { initPaperViews } from "./paper-view.js";
import { initCompare } from "./compare.js";
import { initBook } from "./book-view.js";

initInfo();
initShell();
initSwipe();
initTickers(); // after the swipe, which swallows the click a swipe leaves behind
initDesk();
initMarketsBoard();
// before the market view, which takes every other #/markets/<x>
initHours();
initMarketList();
initVolatility();
initReadings();
initSectors();
initSector();
initStock();
initRotation();
initMarketView();
initResearchBoard();
initLeaderboard();
initStrategy();
initLog();
initMap();
initCorrelation();
initIdeas();
initFindings();
initPaperBoard();
initCompare();
initPaperViews(); // before the book view, which takes every other #/paper/<x>
initBook();
startRouter();
