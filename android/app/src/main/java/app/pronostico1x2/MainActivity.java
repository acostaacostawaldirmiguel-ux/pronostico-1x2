package app.pronostico1x2;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.Map;
import org.json.JSONObject;

/** Muestra la web incluida en la app desde un dominio local reservado; no carga páginas de internet. */
public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private WebView web;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        web = new WebView(this);
        FrameLayout marco = new FrameLayout(this);
        marco.setBackgroundColor(getColor(R.color.rojo));
        marco.addView(web);
        if (Build.VERSION.SDK_INT >= 30) {
            marco.setOnApplyWindowInsetsListener((v, w) -> {
                android.graphics.Insets i = w.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(i.left, i.top, i.right, i.bottom);
                return WindowInsets.CONSUMED;
            });
        } else marco.setFitsSystemWindows(true);
        setContentView(marco);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) { return servir(r.getUrl()); }
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                if (HOST.equals(r.getUrl().getHost())) return false;
                if ("https".equals(r.getUrl().getScheme())) try { startActivity(new Intent(Intent.ACTION_VIEW, r.getUrl())); } catch (Exception e) { /* sin navegador */ }
                return true;
            }
        });
        web.loadUrl("https://" + HOST + "/index.html");
        if (!BuildConfig.DATOS_URL.isEmpty()) new Thread(this::actualizar).start();
    }

    private WebResourceResponse servir(Uri u) {
        String p = u.getPath() == null ? "" : u.getPath().substring(1);
        String tipo = p.endsWith(".html") ? "text/html" : p.endsWith(".json") ? "application/json" : p.endsWith(".woff2") ? "font/woff2" : null;
        if (HOST.equals(u.getHost()) && tipo != null && !p.contains("..")) try {
            File f = descargado();
            InputStream i = p.equals("datos.json") && f.exists() && f.lastModified() > getPackageManager().getPackageInfo(getPackageName(), 0).lastUpdateTime
                ? new FileInputStream(f) : getAssets().open("web/" + p);
            return new WebResourceResponse(tipo, tipo.startsWith("font") ? null : "utf-8", 200, "OK", Map.of("Cache-Control", "no-store"), i);
        } catch (Exception e) { /* cae al 404 */ }
        return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", Map.of(), new ByteArrayInputStream(new byte[0]));
    }

    private File descargado() { return new File(getFilesDir(), "datos.json"); }

    /** Baja datos nuevos; se guardan solo si están completos y se muestran al momento. */
    private void actualizar() {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(BuildConfig.DATOS_URL).openConnection();
            c.setConnectTimeout(15000); c.setReadTimeout(20000);
            if (c.getResponseCode() != 200) return;
            ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] t = new byte[16384]; int n;
            try (InputStream i = c.getInputStream()) { while ((n = i.read(t)) > 0) { o.write(t, 0, n); if (o.size() > 5_000_000) return; } }
            JSONObject j = new JSONObject(o.toString("UTF-8"));
            if (j.getJSONArray("ligas").length() < 5 || !j.has("prueba") || !j.has("pruebaLat")) return;
            File tmp = new File(getFilesDir(), "datos.tmp");
            try (FileOutputStream f = new FileOutputStream(tmp)) { o.writeTo(f); }
            if (!tmp.renameTo(descargado())) throw new IOException();
            runOnUiThread(() -> { if (!isDestroyed()) web.evaluateJavascript("dispatchEvent(new Event('datos'))", null); });
        } catch (Exception e) { /* sin conexión: se siguen usando los datos anteriores */
        } finally { if (c != null) c.disconnect(); }
    }

    @Override protected void onDestroy() { web.destroy(); super.onDestroy(); }
}
