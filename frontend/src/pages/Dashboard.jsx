import Navbar from '../components/Navbar';
import ProjectList from '../components/ProjectList';

export default function Dashboard() {
  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="max-w-6xl mx-auto px-4 py-8">
        <ProjectList />
      </main>
    </div>
  );
}
