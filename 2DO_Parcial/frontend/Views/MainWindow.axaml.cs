using Avalonia.Controls;

namespace frontend.Views
{
    public partial class MainWindow : Window
    {
        public static MainWindow? Instance { get; private set; }

        public MainWindow()
        {
            InitializeComponent();
            Instance = this;

            // Iniciar en la Ventana 1: Login y Registro
            MostrarLogin();
        }

        public void MostrarLogin()
        {
            var formLogin = new FormLogin();
            formLogin.OnLoginSuccess += (sender, args) =>
            {
                // Al iniciar sesión exitosamente, navegar a la Ventana 2: Captura A.V.S
                NavigateTo(new FormCaptura());
            };

            MainContent.Content = formLogin;
        }

        public void NavigateTo(UserControl view)
        {
            MainContent.Content = view;
        }
    }
}
