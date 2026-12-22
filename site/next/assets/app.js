// Start: wire the shell, let every part register its boards and views, then follow the address.
import { initInfo } from "./util.js";
import { initShell } from "./shell.js";
import { startRouter } from "./router.js";
import { initBoards } from "./boards.js";
import { initDesk } from "./desk.js";
import { initHours } from "./hours.js";
import { initMarketView } from "./market-view.js";

initInfo();
initShell();
initDesk();
initBoards();
initHours(); // before the market view, which takes every other #/markets/<x>
initMarketView();
startRouter();
