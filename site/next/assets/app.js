// Start: wire the shell, let every part register its boards and views, then follow the address.
import { initInfo } from "./util.js";
import { initShell } from "./shell.js";
import { startRouter } from "./router.js";
import { initBoards } from "./boards.js";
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

initInfo();
initShell();
initDesk();
initBoards();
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
startRouter();
