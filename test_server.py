import sys
import json
import subprocess
import unittest
from unittest.mock import patch

import server


class ShoppingTests(unittest.TestCase):
    def test_browser_session(self):
        subprocess.run(["node", "-e", r"""
          const assert = require('node:assert/strict');
          const {EventEmitter} = require('node:events');
          const {Readable} = require('node:stream');
          const {session} = require('./browser.cjs');
          const url = 'https://www.lazada.co.th/products/example.html';
          let opened = 0, closed = 0, clicks = 0, current;
          function launch() {
            const id = ++opened;
            const page = {
              isClosed: () => false, setDefaultTimeout() {}, goto() {}, url: () => url,
              locator: () => ({first: () => ({innerText: () => String(id)})}),
              getByRole: () => ({click() { clicks++; throw Error('lost confirmation'); }})
            };
            const context = new EventEmitter();
            context.pages = () => [page];
            context.close = () => { closed++; context.emit('close'); };
            current = context;
            return context;
          }
          const input = Readable.from(['details','add','details','details'].map(
            action => JSON.stringify({action,url}) + '\n'));
          const replies = [];
          session(input, reply => {
            replies.push(reply);
            if (replies.length === 3) current.close();
          }, launch).then(() => {
            assert.deepEqual(replies.map(r => r.result?.title), ['1',undefined,'1','2']);
            assert.equal(replies[1].error, 'lost confirmation');
            assert.deepEqual([opened,closed,clicks], [2,2,1]);
          });
        """], check=True, timeout=10)

    @patch("server.subprocess.Popen")
    def test_one_worker_for_two_calls(self, popen):
        self.addCleanup(server.close_browser)
        proc = popen.return_value
        proc.poll.return_value = None
        proc.stdout.readline.side_effect = ['{"result":[]}\n', '{"result":["item"]}\n']
        self.assertEqual(server.search_products("mouse"), [])
        self.assertEqual(server.view_cart(), ["item"])
        popen.assert_called_once()
        self.assertEqual(proc.stdin.flush.call_count, 2)
        server.close_browser()
        proc.stdin.close.assert_called_once()

    def test_compare(self):
        rows = [{"price_thb": n} for n in [1200, 99, 220]]
        with patch("server.browser", return_value=rows):
            self.assertEqual(server.compare_prices("mouse"), [rows[1], rows[2], rows[0]])

    @patch("server.browser")
    def test_reject_other_domains(self, browser):
        with self.assertRaises(server.ToolError):
            server.get_product_details("https://www.lazada.co.th.example.org/products/test.html")
        browser.assert_not_called()

    @patch("server.browser", return_value={"confirmed": False})
    def test_add_once(self, browser):
        url = "https://www.lazada.co.th/products/example-i123.html"
        self.assertFalse(server.add_to_cart(url)["confirmed"])
        browser.assert_called_once_with("add", url=url)
        with self.assertRaises(server.ToolError):
            server.add_to_cart(url, 2)
        browser.assert_called_once()

    def test_extract(self):
        result = subprocess.check_output(["node", "-e", """
          const {extract} = require('./browser.cjs');
          const card = {innerText:'฿1,249.50 ฿1,500', querySelector: () =>
            ({href:'https://www.lazada.co.th/products/example.html', title:'Mouse'})};
          console.log(JSON.stringify(extract([card,card])));
        """])
        self.assertEqual(json.loads(result), [{"title":"Mouse", "price_thb":1249.5,
                          "url":"https://www.lazada.co.th/products/example.html"}])


class ProtocolTests(unittest.TestCase):
    def test_stdio(self):
        with subprocess.Popen([sys.executable, "server.py"], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True, encoding="utf-8") as proc:
            def send(method, params, request_id=None):
                msg = dict(jsonrpc="2.0", method=method, params=params)
                if request_id is not None:
                    msg["id"] = request_id
                print(json.dumps(msg), file=proc.stdin, flush=True)
                if request_id is not None:
                    return json.loads(proc.stdout.readline())["result"]

            send("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                                    clientInfo=dict(name="test", version="1")), 1)
            send("notifications/initialized", {})
            tools = send("tools/list", {}, 2)
            self.assertEqual({t["name"] for t in tools["tools"]},
                             {"search_products", "compare_prices", "get_product_details", "add_to_cart", "view_cart"})
            result = send("tools/call", dict(name="search_products",
                          arguments={"query": ""}), 3)
            self.assertTrue(result["isError"])
