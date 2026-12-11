using System;
using System.IO;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using System.Collections.Generic;
using frontend.Models;

namespace frontend.Helpers
{
    public static class ApiService
    {
        private static readonly HttpClient _httpClient = new HttpClient
        {
            BaseAddress = new Uri("http://127.0.0.1:8000"),
            Timeout = TimeSpan.FromSeconds(180)
        };

        // INICIO DE SESIÓN
        public static async Task<(bool Exito, string Mensaje)> LoginAsync(string usuario, string contrasena)
        {
            try
            {
                var dto = new UsuarioLoginDTO { Usuario = usuario, Contrasena = contrasena };
                string json = JsonSerializer.Serialize(dto);
                var content = new StringContent(json, Encoding.UTF8, "application/json");

                var response = await _httpClient.PostAsync("/api/login", content);
                string responseBody = await response.Content.ReadAsStringAsync();

                if (response.IsSuccessStatusCode)
                {
                    using var doc = JsonDocument.Parse(responseBody);
                    var root = doc.RootElement;

                    if (root.TryGetProperty("usuario", out var userElem))
                    {
                        if (userElem.TryGetProperty("id_usuario", out var idElem))
                        {
                            UserSession.IdUsuario = idElem.GetInt32();
                        }
                        if (userElem.TryGetProperty("nombre", out var nameElem))
                        {
                            UserSession.Nombre = nameElem.GetString() ?? string.Empty;
                        }
                    }

                    UserSession.Usuario = usuario;
                    return (true, "Inicio de sesión correcto.");
                }
                else
                {
                    using var doc = JsonDocument.Parse(responseBody);
                    string detail = doc.RootElement.TryGetProperty("detail", out var elem)
                        ? elem.GetString() ?? "Error de autenticación."
                        : "Error de autenticación.";
                    return (false, detail);
                }
            }
            catch (Exception ex)
            {
                return (false, $"Error al conectar con la API: {ex.Message}");
            }
        }

        // REGISTRO DE USUARIO
        public static async Task<(bool Exito, string Mensaje)> RegisterAsync(UsuarioRegistroDTO datos)
        {
            try
            {
                string json = JsonSerializer.Serialize(datos);
                var content = new StringContent(json, Encoding.UTF8, "application/json");

                var response = await _httpClient.PostAsync("/api/registro", content);
                string responseBody = await response.Content.ReadAsStringAsync();

                if (response.IsSuccessStatusCode)
                {
                    var res = JsonSerializer.Deserialize<RespuestaApiDTO>(responseBody);
                    return (true, res?.Mensaje ?? "Usuario registrado con éxito.");
                }
                else
                {
                    using var doc = JsonDocument.Parse(responseBody);
                    string detail = doc.RootElement.TryGetProperty("detail", out var elem)
                        ? elem.GetString() ?? "Error al registrar usuario."
                        : "Error al registrar usuario.";
                    return (false, detail);
                }
            }
            catch (Exception ex)
            {
                return (false, $"Error al conectar con la API: {ex.Message}");
            }
        }

        // STREAMS DE VIDEO
        public static async Task<Stream> GetVideoMaskAsync(CancellationToken token)
        {
            var request = new HttpRequestMessage(HttpMethod.Get, "/api/video-mask");
            var response = await _httpClient.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, token);
            return await response.Content.ReadAsStreamAsync(token);
        }

        public static async Task<Stream> GetVideo(CancellationToken token)
        {
            var request = new HttpRequestMessage(HttpMethod.Get, "/video/");
            var response = await _httpClient.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, token);
            return await response.Content.ReadAsStreamAsync(token);
        }

        // PREPROCESAMIENTO DE IMAGEN SECUENCIAL (Aplica sobre los bytes actuales acumulados)
        public static async Task<byte[]?> PreprocesarBytesAsync(byte[] imageBytes, string filtro, int kernelSize, int umbral, int iterErode, int iterDilate)
        {
            try
            {
                using var form = new MultipartFormDataContent();
                form.Add(new ByteArrayContent(imageBytes), "file", "current_frame.png");
                form.Add(new StringContent(filtro), "filtro");
                form.Add(new StringContent(kernelSize.ToString()), "kernel_size");
                form.Add(new StringContent(umbral.ToString()), "umbral");
                form.Add(new StringContent(iterErode.ToString()), "iter_erode");
                form.Add(new StringContent(iterDilate.ToString()), "iter_dilate");

                var response = await _httpClient.PostAsync("/api/preprocesar", form);
                if (response.IsSuccessStatusCode)
                {
                    return await response.Content.ReadAsByteArrayAsync();
                }
                return null;
            }
            catch
            {
                return null;
            }
        }

        // EJECUTAR ALGORITMO: Trabaja directamente sobre los bytes de la imagen preprocesada actual
        public static async Task<(bool Exito, string Resultado, byte[]? ImagenSalida)> EjecutarAlgoritmoAsync(
            byte[] bytesProcesada, string algoritmo)
        {
            try
            {
                using var form = new MultipartFormDataContent();
                form.Add(new ByteArrayContent(bytesProcesada), "file_procesada", "procesada.png");
                form.Add(new StringContent(algoritmo), "algoritmo");

                var response = await _httpClient.PostAsync("/api/ejecutar-algoritmo", form);
                if (response.IsSuccessStatusCode)
                {
                    string body = await response.Content.ReadAsStringAsync();
                    using var doc = JsonDocument.Parse(body);
                    var root = doc.RootElement;
                    string resTexto = root.GetProperty("resultado").GetString() ?? "";
                    string hexImg = root.GetProperty("imagen_salida_base64").GetString() ?? "";
                    byte[] imgBytes = Convert.FromHexString(hexImg);

                    return (true, resTexto, imgBytes);
                }
                return (false, "Error al ejecutar algoritmo en el servidor", null);
            }
            catch (Exception ex)
            {
                return (false, ex.Message, null);
            }
        }

        // GUARDAR IMAGEN ORIGINAL EN imagenes_capturadas
        public static async Task<int> GuardarImagenOriginalAsync(int idUsuario, string nombreArchivo, byte[] imagenOriginalBytes)
        {
            try
            {
                using var form = new MultipartFormDataContent();
                form.Add(new StringContent(idUsuario.ToString()), "id_usuario");
                form.Add(new StringContent(string.IsNullOrWhiteSpace(nombreArchivo) ? "capture.png" : nombreArchivo), "nombre_archivo");
                form.Add(new ByteArrayContent(imagenOriginalBytes), "file", string.IsNullOrWhiteSpace(nombreArchivo) ? "capture.png" : nombreArchivo);

                var response = await _httpClient.PostAsync("/api/guardar-imagen-original", form);
                if (response.IsSuccessStatusCode)
                {
                    string body = await response.Content.ReadAsStringAsync();
                    using var doc = JsonDocument.Parse(body);
                    if (doc.RootElement.TryGetProperty("id_imagen", out var idElem) && idElem.ValueKind == JsonValueKind.Number)
                    {
                        return idElem.GetInt32();
                    }
                }
                return 0;
            }
            catch
            {
                return 0;
            }
        }

        // GUARDAR EN SQL (registros_procesamiento + respaldo en imagenes_capturadas si aún no existe id_imagen)
        public static async Task<(bool Exito, string Mensaje, int IdImagen)> GuardarEnSQLAsync(
            int idUsuario, string filtro, string kernelSize, int umbral, int iterErode, int iterDilate,
            string algoritmo, string contenidoResultado, byte[] imagenProcesadaBytes,
            int idImagen = 0, string nombreArchivo = "capture.png", byte[]? imagenOriginalBytes = null)
        {
            try
            {
                using var form = new MultipartFormDataContent();
                form.Add(new StringContent(idUsuario.ToString()), "id_usuario");
                form.Add(new StringContent(filtro), "filtro");
                form.Add(new StringContent(kernelSize), "kernel_size");
                form.Add(new StringContent(umbral.ToString()), "umbral");
                form.Add(new StringContent(iterErode.ToString()), "iter_erode");
                form.Add(new StringContent(iterDilate.ToString()), "iter_dilate");
                form.Add(new StringContent(algoritmo), "algoritmo");
                form.Add(new StringContent(contenidoResultado), "contenido_resultado");
                form.Add(new ByteArrayContent(imagenProcesadaBytes), "file", "process.png");

                if (idImagen > 0)
                {
                    form.Add(new StringContent(idImagen.ToString()), "id_imagen");
                }
                if (!string.IsNullOrWhiteSpace(nombreArchivo))
                {
                    form.Add(new StringContent(nombreArchivo), "nombre_archivo");
                }
                if (idImagen <= 0 && imagenOriginalBytes != null && imagenOriginalBytes.Length > 0)
                {
                    form.Add(new ByteArrayContent(imagenOriginalBytes), "file_original", string.IsNullOrWhiteSpace(nombreArchivo) ? "capture.png" : nombreArchivo);
                }

                var response = await _httpClient.PostAsync("/api/guardar-sql", form);
                string body = await response.Content.ReadAsStringAsync();

                if (response.IsSuccessStatusCode)
                {
                    using var doc = JsonDocument.Parse(body);
                    string msg = doc.RootElement.GetProperty("mensaje").GetString() ?? "Guardado correctamente";
                    int idImgDevuelto = idImagen;
                    if (doc.RootElement.TryGetProperty("id_imagen", out var idImgElem) && idImgElem.ValueKind == JsonValueKind.Number)
                    {
                        idImgDevuelto = idImgElem.GetInt32();
                    }
                    return (true, msg, idImgDevuelto);
                }
                return (false, "Error al registrar en la base de datos.", idImagen);
            }
            catch (Exception ex)
            {
                return (false, ex.Message, idImagen);
            }
        }

        // CONSULTAR LISTA DE REGISTROS (Ventana 4: R1, R2, R3...)
        public static async Task<List<RegistroProcesamientoDTO>> ConsultarRegistrosAsync(int? idUsuario = null)
        {
            try
            {
                string url = idUsuario.HasValue 
                    ? $"/api/consultar-registros?id_usuario={idUsuario.Value}" 
                    : "/api/consultar-registros";

                var response = await _httpClient.GetAsync(url);
                if (response.IsSuccessStatusCode)
                {
                    string body = await response.Content.ReadAsStringAsync();
                    var res = JsonSerializer.Deserialize<RespuestaConsultaRegistrosDTO>(body);
                    return res?.Registros ?? new List<RegistroProcesamientoDTO>();
                }
                return new List<RegistroProcesamientoDTO>();
            }
            catch
            {
                return new List<RegistroProcesamientoDTO>();
            }
        }

        // OBTENER IMAGEN PROCESADA FINAL POR ID DE REGISTRO
        public static async Task<byte[]?> ObtenerImagenRegistroAsync(int idRegistro)
        {
            try
            {
                var response = await _httpClient.GetAsync($"/api/registro-imagen/{idRegistro}");
                if (response.IsSuccessStatusCode)
                {
                    return await response.Content.ReadAsByteArrayAsync();
                }
                return null;
            }
            catch
            {
                return null;
            }
        }
    }
}
